"""Capability guards and Linux startup recovery, without making software a GPU pass."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/linux'))
from graphics_evidence import inspect
sys.path.insert(0,str(ROOT/'tools/validation'))
from lua import run


class Graphics(unittest.TestCase):
    def test_device_evidence(self):
        self.assertEqual(inspect('Backend: vulkan')['hardware'],'unverified')
        self.assertEqual(inspect('Renderer: llvmpipe (LLVM)')['hardware'],'software')
        self.assertEqual(inspect('Device ID: 0x0 Type: cpu')['hardware'],'software')
        self.assertEqual(inspect('Vulkan device selected: Radeon\nDevice ID: 0x1900 Type: integrated_gpu\nOther GPU: llvmpipe')['hardware'],'hardware')
        self.assertEqual(inspect('Renderer: AMD Radeon','Accelerated: yes\nOpenGL renderer string: AMD Radeon')['hardware'],'hardware')

    def test_capabilities_and_unknown_api(self):
        source='''
        sys={get_config_string=function(k,d) return d end,get_engine_info=function() return {is_debug=false} end,
            get_sys_info=function() return {system_name="Linux"} end}
        local count=0
        graphics={CONTEXT_FEATURE_INSTANCING=7,get_adapter_info=function()
            count=count+1;return {family="vulkan",features={7},limits={max_texture_size_2d=2048,max_framebuffer_height=1024}}
            end,get_engine_adapters=function() return {"vulkan","opengl"} end}
        local d=require "game.render.diagnostics"
        d.init();d.init();assert(count==1 and d.hardware=="unverified")
        assert(d.supports("INSTANCING")==true and d.supports("COMPUTE_SHADER")==nil)
        assert(d.target_fits(1280,720) and not d.target_fits(1280,1080) and not d.target_fits(4096,720))
        d.info={};assert(d.target_fits(1280,720) and d.supports("INSTANCING")==nil)
        assert(not d.target_fits(0,0))
        local q=require "game.render.quality"
        assert(q.set("low")=="LOW" and q.set("invalid")=="HIGH")
        package.loaded["game.render.diagnostics"]=nil;graphics={}
        d=require "game.render.diagnostics";d.init();assert(d.info.family==nil and #d.adapters==0)
        '''
        self.assertEqual(run(source),0)

    def test_runtime_preferences_and_native_gui_resolution(self):
        source='''
        hash=function(v) return v end
        local osname="Linux";local swap,frequency,posted
        sys={get_sys_info=function() return {system_name=osname} end,
            set_vsync_swap_interval=function(v) swap=v end,
            set_update_frequency=function(v) frequency=v end}
        msg={post=function(url,id,p) assert(url=="@render:" and id=="preferences");posted=p end}
        package.loaded["game.core.audio.service"]={focus_gain=function() end}
        local profile=require("game.core.progression.profile").sanitize({})
        local runtime=require "game.core.preferences.runtime"
        runtime.apply(profile);assert(swap==1 and frequency==0)
        profile.preferences.graphics.vsync=false;profile.preferences.graphics.frame_limit=144
        runtime.apply(profile);assert(swap==0 and frequency==144)
        osname="HTML5";swap=nil;frequency=nil;runtime.apply(profile)
        assert(swap==nil and frequency==nil and not runtime.available({desktop=true}))
        vmath={vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end}
        local renderprefs=require "game.render.preferences"
        local scene={views={{constants={toon={y=1}}},{constants={toon={y=1}}}}}
        posted.render_scale=.67;posted.bloom=true;posted.reduced_flashing=true;posted.reduced_brightness=true
        posted.surface_detail=false;posted.color_grade=true;renderprefs.apply(scene,posted)
        local w,h=renderprefs.dimensions(scene,1920,1080)
        assert(w==1286 and h==724 and scene.post_enabled and scene.bloom==.06)
        for _,pass in ipairs(scene.views) do
            assert(pass.constants.toon.y==0 and pass.constants.comfort.x==0 and pass.constants.comfort.y==.35)
            assert(pass.constants.color_grade.x==0,"grade is applied only once in the post pass")
        end
        posted.render_scale=1;posted.bloom=false;renderprefs.apply(scene,posted)
        w,h=renderprefs.dimensions(scene,1920,1080)
        assert(w==1920 and h==1080 and not scene.post_enabled and scene.views[1].constants.color_grade.x==1)
        '''
        self.assertEqual(run(source),0)

    def fixture(self,primary,rescue='touch "$status.ready"; sleep 0.3; exit 0'):
        with tempfile.TemporaryDirectory(prefix='riff graphics ') as directory:
            root=Path(directory)
            shutil.copy2(ROOT/'tools/linux/riff-racers',root/'riff-racers')
            prefix='''#!/bin/sh
            for arg in "$@"; do
                case "$arg" in --config=racing.graphics_status_file=*) status=${arg#*=};status=${status#*=} ;; esac
            done
            printf '%s\\n' "$0" >> "$XDG_STATE_HOME/invocations"
            '''
            for name,body in [('Game.x86_64',primary),('Game.opengl.x86_64',rescue)]:
                path=root/name;path.write_text(prefix+body+'\n');path.chmod(0o755)
            result=subprocess.run([str(root/'riff-racers')],env={**os.environ,'XDG_STATE_HOME':directory,'RIFF_NO_DIALOG':'1'},
                                  capture_output=True,text=True,timeout=5)
            calls=(root/'invocations').read_text().splitlines()
            statuses=[p.read_text().strip() for p in root.glob('riff_racers/startup.*/status')]
            return result,calls,statuses

    def test_missing_loader_rescues(self):
        result,calls,_=self.fixture("echo 'libvulkan.so.1: cannot open shared object file' >&2; exit 127")
        self.assertEqual(result.returncode,0);self.assertEqual(len(calls),2)

    def test_adapter_install_failure_can_exit_zero(self):
        result,calls,_=self.fixture('echo "Could not install a graphics adapter. No compatible adapter was found."; exit 0')
        self.assertEqual(result.returncode,0);self.assertEqual(len(calls),2)

    def test_software_rescues_once_then_warns_nonfatally(self):
        result,calls,statuses=self.fixture("echo 'Vulkan device selected: llvmpipe'; sleep 2",
            "echo 'Renderer: llvmpipe';touch \"$status.ready\";sleep 0.4;exit 0")
        self.assertEqual(result.returncode,0);self.assertEqual(len(calls),2);self.assertEqual(statuses,['software'])

    def test_unrelated_failure_is_not_retried(self):
        for code in (7,90):
            result,calls,_=self.fixture('echo "ERROR:SCRIPT: failure"; exit '+str(code))
            self.assertEqual(result.returncode,code);self.assertEqual(len(calls),1)

    def test_failure_after_application_ready_is_not_retried(self):
        result,calls,_=self.fixture('touch "$status.ready";echo "Failed to create Vulkan context";exit 3')
        self.assertEqual(result.returncode,3);self.assertEqual(len(calls),1)
