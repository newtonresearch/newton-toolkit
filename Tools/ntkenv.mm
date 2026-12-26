// ntkenv <file.newtonscript> -- evaluate a file in an NTX-like build environment and print the result
#include <NTK/Newton.h>
#include <NTK/Objects.h>
#include <NTK/Globals.h>
#include <NTK/Funcs.h>
#include <NTK/Pipes.h>
#include <cstdio>
extern Ref UnflattenRef(CPipe & inPipe);
extern Ref ParseFile(const char * inFilename);
#define CTX NTX_CONTEXT "/"
int main(int argc, char ** argv) {
	ParseFile(CTX "GlobalInit.newtonscript");
	{ CStdIOPipe pipe(CTX "Platforms/Newton 2.1", "r"); RefVar platform(UnflattenRef(pipe));
	  DoMessage(GetFrameSlot(platform, MakeSymbol("installer")), MakeSymbol("install"), RA(NILREF)); }
	ParseFile(CTX "GlobalData.newtonscript");
	ParseFile(CTX "GlobalFunctions.newtonscript");
	ParseFile(CTX "BuildFunctions.newtonscript");
	DefGlobalVar(MakeSymbol("printDepth"), MAKEINT(6));
	RefVar r(ParseFile(argv[1]));
	PrintObject(r, 0); printf("\n");
}
