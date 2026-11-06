"""Run real Lua using an installed executable or the Linux Lua shared library."""
import ctypes, ctypes.util, os, shlex, shutil, subprocess

def run(source):
    source='io.stdout:setvbuf("line")\n'+source
    # Explicit engine-compatible lane, e.g. RIFF_QA_LUA='luajit -joff'. All
    # assertions still run; the default portable PUC Lua lane stays unchanged.
    requested=shlex.split(os.environ.get('RIFF_QA_LUA',''))
    if requested:
        if not shutil.which(requested[0]):raise RuntimeError('Requested Lua interpreter not found: '+requested[0])
        return subprocess.run([*requested,'-'],input=source,text=True).returncode
    executable=next((shutil.which(x) for x in ('lua5.4','lua5.3','lua') if shutil.which(x)),None)
    # Fedora names its PUC Lua library lua-5.4. Prefer the same reference interpreter
    # even when only its library is installed: JIT compilation itself grows memory
    # while allocation tests have the collector stopped.
    library=next((ctypes.util.find_library(x) for x in ('lua5.4','lua-5.4','lua5.3','lua-5.3') if ctypes.util.find_library(x)),None)
    if not executable and not library: executable=shutil.which('luajit')
    if executable:
        result=subprocess.run([executable,'-'],input=source,text=True)
        return result.returncode
    if not library: raise RuntimeError('Install lua5.4 or liblua5.4-0 to run checks')
    lib=ctypes.CDLL(library)
    lib.luaL_newstate.restype=ctypes.c_void_p
    lib.luaL_openlibs.argtypes=[ctypes.c_void_p]
    lib.luaL_loadstring.argtypes=[ctypes.c_void_p,ctypes.c_char_p]; lib.luaL_loadstring.restype=ctypes.c_int
    lib.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ssize_t,ctypes.c_void_p]
    lib.lua_pcallk.restype=ctypes.c_int
    lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.POINTER(ctypes.c_size_t)]
    lib.lua_tolstring.restype=ctypes.c_char_p
    lib.lua_close.argtypes=[ctypes.c_void_p]
    state=lib.luaL_newstate(); lib.luaL_openlibs(state)
    status=lib.luaL_loadstring(state,source.encode())
    if status==0: status=lib.lua_pcallk(state,0,0,0,0,None)
    if status: print('LUA FAIL:',lib.lua_tolstring(state,-1,None).decode())
    lib.lua_close(state)
    return status
