# Tools

Command-line helpers for building and checking Newton packages with NTX.

| Tool | What it does |
| --- | --- |
| `ntxbuild.sh Project.newtonproj` | Builds NTX if needed, builds the project headlessly (`NTX -build`), then validates the package with `pkgcheck.py`. |
| `pkgcheck.py file.newtonpkg [--dump] [--depth N]` | Independent, strict package walker written from the package format: checks the header, part directory, object sizes, pointers and frame maps. `--dump` pretty-prints the part frame. |
| `pkgicon.py file.newtonpkg` | Prints a form part's Extras icon (bits and mask) as text. |
| `ntkenv file.newtonscript` | Evaluates NewtonScript in an NTX-like build environment (platform file, global data and functions, `BuildFunctions`) and prints the result. |
| `nsoftool in [script out]` | Dumps an NSOF file (`.newtonproj`, `.newtonlayout`), or evaluates `script` with the object bound to `p` and writes the result to `out`. |
| `pkgdump file.newtonpkg` | Reads a package with the framework's own package reader and prints its parts. |
| `emu.py` | Drives the Einstein emulator: start it (in a window, or headless), evaluate NewtonScript, install packages, open apps, tap and draw, take screenshots, save and restore states. See below. |

Build the native tools (`ntkenv`, `nsoftool`, `pkgdump`) with `make`. They link against `../NTK.framework`, so rebuild them after updating it.

`./ntkenv` and the others run through `private-store.sh`, which gives each run a private, throwaway Newton store. The framework's store (`~/Library/Application Support/Newton/Internal`, shared by NTX, NCX and the emulator) often cannot be reopened after a process is killed, so the tools never touch it. `ntxbuild.sh` likewise uses a private store, under `~/Library/Caches/ntxbuild` (override with `NTX_WORK`).

## The emulator (`emu.py`)

`emu.py` runs [Einstein](https://github.com/pguyot/Einstein) with an MP2000 ROM and controls it from the command line, for install, run and inspect cycles. It needs a build of Einstein that has remote control (`TRemoteControl`, the `--control` option): the windowed app from `cmake --preset fltk && cmake --build --preset fltk`, the headless one from the `headless` preset.

```sh
./emu.py start --window              # a window you can watch and use; resumes where it was quit
./emu.py install ../Demos/Hello/Hello.newtonpkg
./emu.py open 'Hello:NEWTDEV'
./emu.py ns 'GetRoot().|Hello:NEWTDEV|:ChildViewFrames()'
./emu.py tap 155 247                 # screen coordinates, 320 x 480
./emu.py stroke 50 175 90 160 130 185
./emu.py shot /tmp/screen.png
./emu.py save base                   # states/base.state: memory and flash
./emu.py stop
```

- `ns` and `nsfile` print the result in full (frames and arrays to a depth), and any exception with its error code; output of the Newton's `Print` and `Write` comes first. Exit status 2 means an exception.
- `install` removes an installed copy first and returns once the package is on the store.
- Headless `start` restores `states/headless-base.state` if there is one (a state saved by the window cannot be restored headless: the REx differs, so the ROM checksum does) (`--cold` boots from the flash instead), so every run starts from the same Newton. `start --window --state NAME` restores a state in the window.
- Both modes use the same flash. The window gets a private `$HOME` (`window-home`), so your own Einstein settings stay as they are.
- Files go to `../../emu` (`EMU_HOME`); the ROM is read from `../../roms/2000` (`EMU_ROM_DIR`). `guest.log` holds the Newton's output.
