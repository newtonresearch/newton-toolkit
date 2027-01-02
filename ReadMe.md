Newton Toolkit for Mac OS X (NTX)
====
The NTX application is intended to be a replacement for NTK.
There is still a lot of work to do! However, you can already use it as a NewtonScript playground.
Try executing the scripts in the Demos folder to get a flavour of what’s possible. (Select text, press fn-return to execute.)


BUILDING
----
Open `NTX.xcodeproj` in Xcode. It builds a universal app (Apple Silicon and Intel) for macOS 11 and later. On the
command line:

    xcodebuild -project NTX.xcodeproj -scheme NTX -destination generic/platform=macOS

Without the `-destination`, `xcodebuild` builds only for the Mac it runs on.

Recent versions of Xcode no longer support targeting macOS 11.0 and stop with an error. With one of those, add
`MACOSX_DEPLOYMENT_TARGET=12.0` to the command instead of changing the project. The app then needs macOS 12.


DEPENDENCIES
----
The interesting Newton stuff is done by the [NTK.framework](https://github.com/newtonresearch/newton-framework)
which you will need to check out separately if you want to tinker with it.
Update the reference from the NTX project to point to your copy of the NTK.framework.
If modifying the framework, life is a lot easier once you create an Xcode workspace including the two projects
so that changes to the framework are picked up automatically when you build the app.
I don’t know how to express that dependency in GitHub.


File types
----
Files must have the appropriate extension to be recognised by NTX.

File type | Extension
--- | ---
Project | .newtonproj
NewtonScript | .newtonscript
Layout | .newtonlayout
Stream | .newtonstream
Package | .newtonpkg


HEADLESS BUILDS
----
NTX can build a project without its UI, which is handy from a terminal or a script:

    NTX.app/Contents/MacOS/NTX -build path/to/Project.newtonproj

Progress and errors go to stderr/stdout; the package is written next to the project
as `<Project>.newtonpkg`, and the exit status is 0 only if a package was written.

`Tools/ntxbuild.sh path/to/Project.newtonproj` wraps this: it builds NTX if needed, runs
the build with a private Newton store and checks the package. See `Tools/README.md`.

`Demos/Hello` is an application written entirely as NewtonScript text: a script item
marked as the main layout supplies the application’s base view template as the value
of its last expression, so no `.newtonlayout` is needed.

Its Extras icon is drawn as text too, with the build-time function `IconFromText`
(defined in `NTX/Context/BuildFunctions.newtonscript`): one string per row, `#` for
black. The icon's mask is worked out from the drawing's outline; use
`IconFromTextAndMask(rows, maskRows)` to give it explicitly.

    SetPartFrameSlot('icon, IconFromText([
        "..####..",
        ".#....#.",
        "..####.."]));
