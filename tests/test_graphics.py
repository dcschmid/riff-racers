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
            get_config_int=function(key,default) return default end,
            set_vsync_swap_interval=function(v) swap=v end,
            set_update_frequency=function(v) frequency=v end}
        msg={post=function(url,id,p) assert(url=="@render:" and id=="preferences");posted=p end}
        package.loaded["game.core.audio.service"]={focus_gain=function() end}
        local profile=require("game.core.progression.profile").sanitize({})
        local runtime=require "game.core.preferences.runtime"
        local quality=require "game.render.quality"
        runtime.apply(profile);assert(swap==1 and frequency==0 and posted.target_fps==60)
        assert(quality.auto() and quality.base_tier()=="MEDIUM","AUTO starts on the conservative tier")
        profile.preferences.graphics.vsync=false;profile.preferences.graphics.frame_limit=30
        runtime.apply(profile);assert(swap==0 and frequency==30 and posted.target_fps==30,"a 30 FPS cap lowers the AUTO target")
        profile.preferences.graphics.frame_limit=144
        runtime.apply(profile);assert(swap==0 and frequency==144 and posted.target_fps==60)
        profile.preferences.graphics.quality="ULTRA";profile.preferences.graphics.dynamic_resolution="OFF"
        runtime.apply(profile);assert(quality.setting()=="ULTRA" and quality.current().render_scale==1 and quality.max_pressure()==0)
        profile.preferences.graphics.quality="PERFORMANCE";profile.preferences.graphics.render_scale=0
        runtime.apply(profile);assert(quality.current().render_scale==.70 and quality.current().bloom==0)
        profile.preferences.graphics.render_scale=90
        runtime.apply(profile);assert(quality.current().render_scale==.90,"an explicit scale overrides the preset")
        osname="HTML5";swap=nil;frequency=nil;runtime.apply(profile)
        assert(swap==nil and frequency==nil and not runtime.available({desktop=true}) and not runtime.available({hidden=true}))
        vmath={vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end}
        local renderprefs=require "game.render.preferences"
        local scene={views={{constants={}},{constants={}}}}
        posted.reduced_flashing=true;posted.reduced_brightness=true;posted.target_fps=45
        renderprefs.apply(scene,posted)
        assert(scene.reduced_brightness and scene.reduced_flashing and scene.target_fps==45)
        for _,pass in ipairs(scene.views) do assert(pass.constants.comfort.x==0 and pass.constants.comfort.y==.35) end
        local w,h=renderprefs.dimensions(1920,1080,.67)
        assert(w==1286 and h==724,"internal world resolution is rounded from the window and the scale")
        w,h=renderprefs.dimensions(1920,1080,1);assert(w==1920 and h==1080)
        '''
        self.assertEqual(run(source),0)

    def fixture(self,primary,rescue='touch "$status.ready"; sleep 0.3; exit 0',args=()):
        with tempfile.TemporaryDirectory(prefix='riff graphics ') as directory:
            root=Path(directory)
            shutil.copy2(ROOT/'tools/linux/riffcharged-racing',root/'riffcharged-racing')
            prefix='''#!/bin/sh
            for arg in "$@"; do
                case "$arg" in --config=racing.graphics_status_file=*) status=${arg#*=};status=${status#*=} ;; esac
            done
            printf '%s\\n' "$0" >> "$XDG_STATE_HOME/invocations"
            '''
            for name,body in [('Game.x86_64',primary),('Game.opengl.x86_64',rescue)]:
                path=root/name;path.write_text(prefix+body+'\n');path.chmod(0o755)
            result=subprocess.run([str(root/'riffcharged-racing'),*args],env={**os.environ,'XDG_STATE_HOME':directory,'RIFF_NO_DIALOG':'1'},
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

    def test_new_engine_failure_texts_are_known(self):
        # The words of Defold 1.14.2 when every graphics interface failed (measured: the launcher did not know them and ended without a word).
        text="echo 'ERROR:ENGINE: Failed to open the graphics window: -1.';echo 'FATAL:ENGINE: Unable to create the graphics context.';exit 1"
        result,calls,_=self.fixture(text)
        self.assertEqual(result.returncode,0);self.assertEqual(len(calls),2)
        result,calls,_=self.fixture(text,text)
        self.assertEqual(result.returncode,1);self.assertEqual(len(calls),2);self.assertIn('update or install your GPU drivers',result.stderr)

    def test_engine_that_changed_the_interface_itself_is_left_alone(self):
        result,calls,_=self.fixture("echo 'ERROR:ENGINE: Failed to open the graphics window: -1.';"
            "echo 'WARNING:ENGINE: Graphics initialization failed. Retrying with the next supported adapter.';exit 0")
        self.assertEqual(result.returncode,0);self.assertEqual(len(calls),1);self.assertNotIn('GPU drivers',result.stderr)

    def test_vulkan_by_name_without_a_driver_rescues(self):
        # A Debug engine names the reason, a Release engine of 1.14.2 ends with code 1 and an empty log.
        for body in ("echo \"ERROR:ENGINE: Failed to install graphics adapter 'vulkan': RESULT_ADAPTER_UNSUPPORTED\";exit 1",'exit 1'):
            result,calls,_=self.fixture(body,args=('--backend=vulkan',))
            self.assertEqual(result.returncode,0);self.assertEqual(len(calls),2)
        result,calls,_=self.fixture('exit 1')
        self.assertEqual(result.returncode,1);self.assertEqual(len(calls),1)

    def test_backend_by_name_beats_the_saved_renderer(self):
        # The flag keeps the game from restarting into the renderer of the profile (core/preferences/renderer.lua).
        body='touch "$status.ready"; case " $* " in *" --config=racing.renderer_fixed=1 "*) exit 21 ;; esac; exit 20'
        self.assertEqual(self.fixture(body,args=('--backend=vulkan',))[0].returncode,21)
        self.assertEqual(self.fixture(body)[0].returncode,20)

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
