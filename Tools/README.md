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

Build the native tools (`ntkenv`, `nsoftool`, `pkgdump`) with `make`. They link against `../NTK.framework`, so rebuild them after updating it.

`./ntkenv` and the others run through `private-store.sh`, which gives each run a private, throwaway Newton store. The framework's store (`~/Library/Application Support/Newton/Internal`, shared by NTX, NCX and the emulator) often cannot be reopened after a process is killed, so the tools never touch it. `ntxbuild.sh` likewise uses a private store, under `~/Library/Caches/ntxbuild` (override with `NTX_WORK`).
