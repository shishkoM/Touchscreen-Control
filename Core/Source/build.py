#!/usr/bin/env python3
"""Rebuild both Windows GUI launchers; no Windows SDK or C runtime needed.
Requires clang and lld-link 17.0.0. Run from an extracted trusted package.
Default mode verifies complete byte equality without overwriting package files.
"""
import argparse, hashlib, os, pathlib, subprocess, tempfile
SRC = pathlib.Path(__file__).resolve().parent
ROOT = SRC.parent
LIBS = ('kernel32', 'cfgmgr32', 'shell32', 'ole32', 'user32', 'oleaut32', 'advapi32')
TARGETS = {'x64': 'x86_64-pc-windows-msvc', 'arm64': 'aarch64-pc-windows-msvc'}

def run(args, cwd):
    subprocess.run(args, cwd=cwd, check=True)

def build(work, arch, clang, lld):
    work.mkdir(parents=True)
    for lib in LIBS:
        run([lld, '/lib', '/def:' + str(SRC / (lib+'.def')), '/machine:'+arch,
             '/out:'+lib+'.lib'], work)
    run([clang, '--target='+TARGETS[arch], '-Oz', '-ffreestanding', '-fno-builtin',
         '-fno-stack-protector', '-Werror', '-c', str(SRC/'launcher.c'), '-o', 'launcher.obj'], work)
    run([lld, '/machine:'+arch, '/entry:entry', '/subsystem:windows,6.0',
         '/nodefaultlib', '/incremental:no', '/Brepro', '/manifest:embed', '/manifestinput:'+str(SRC/'compat.manifest'),
         "/manifestuac:level='asInvoker' uiAccess='false'", '/out:launcher.exe',
         'launcher.obj', *[lib+'.lib' for lib in LIBS]], work)
    return (work/'launcher.exe').read_bytes()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--clang', default=os.environ.get('CLANG','clang'))
    parser.add_argument('--lld', default=os.environ.get('LLD_LINK','lld-link'))
    parser.add_argument('--output', type=pathlib.Path, help='write rebuilt files to this directory instead of checking package binaries')
    args = parser.parse_args()
    for tool in (args.clang,args.lld):
        version = subprocess.check_output([tool,'--version'],text=True).splitlines()[0]
        print(version,flush=True)
        if '17.0.0' not in version:
            raise SystemExit('The recorded build uses LLVM 17.0.0; a different compiler may produce different bytes.')
    if args.output: args.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='touch-build-') as temp:
        for arch in TARGETS:
            a=build(pathlib.Path(temp)/('first-'+arch),arch,args.clang,args.lld)
            b=build(pathlib.Path(temp)/('second-'+arch),arch,args.clang,args.lld)
            if a!=b: raise SystemExit('Non-deterministic build: '+arch)
            name='TouchscreenToggle-'+arch+'.exe'
            print(name,hashlib.sha256(a).hexdigest(),len(a),'bytes; independent builds identical',flush=True)
            if args.output: (args.output/name).write_bytes(a)
            elif a!=(ROOT/name).read_bytes(): raise SystemExit('Package mismatch: '+name)
            else: print('Exact package match: '+name,flush=True)
if __name__=='__main__': main()
