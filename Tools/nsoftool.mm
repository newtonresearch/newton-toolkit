// nsoftool <in.nsof>                       dump as NewtonScript
// nsoftool <in.nsof> '<script>' <out.nsof> run script with global p bound to the object, write p back
#include <NTK/Newton.h>
#include <NTK/Objects.h>
#include <NTK/Globals.h>
#include <NTK/Funcs.h>
#include <NTK/Pipes.h>
#include <cstdio>
#define CTX NTX_CONTEXT "/"
extern Ref UnflattenRef(CPipe & inPipe);
extern void FlattenRef(RefArg inRef, CPipe & inPipe);
extern Ref ParseFile(const char * inFilename);
extern Ref ParseString(RefArg inStr);
int main(int argc, char ** argv) {
	ParseFile(CTX "GlobalInit.newtonscript");
	RefVar obj;
	{ CStdIOPipe pipe(argv[1], "r"); obj = UnflattenRef(pipe); }
	if (argc >= 4) {
		DefGlobalVar(MakeSymbol("p"), obj);
		InterpretBlock(ParseString(MakeStringFromCString(argv[2])), RA(NILREF));
		obj = GetGlobalVar(MakeSymbol("p"));
		CStdIOPipe out(argv[3], "w");
		FlattenRef(obj, out);
	}
	DefGlobalVar(MakeSymbol("printDepth"), MAKEINT(12));
	PrintObject(obj, 0); printf("\n");
	return 0;
}
