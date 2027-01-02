// pkgdump <file.newtonpkg> -- read a package with newton-framework's NewtonPackage and print it
#include <NTK/Newton.h>
#include <NTK/Objects.h>
#include <NTK/Globals.h>
#include <NTK/NewtonPackage.h>
#include <cstdio>
#define CTX NTX_CONTEXT "/"
extern Ref ParseFile(const char * inFilename);
static unsigned be32(const void * p) { const unsigned char * b = (const unsigned char *)p; return b[0]<<24|b[1]<<16|b[2]<<8|b[3]; }
int main(int argc, char ** argv) {
	ParseFile(CTX "GlobalInit.newtonscript");
	NewtonPackage pkg(argv[1]);
	PackageDirectory * dir = pkg.directory();
	if (!dir) { printf("not a package\n"); return 1; }
	printf("signature %.8s  id %.4s  numParts %u  size %u  dirSize %u\n",
		dir->signature, (char *)&dir->id, dir->numParts, dir->size, dir->directorySize);
	for (ArrayIndex i = 0; i < dir->numParts; ++i) {
		const PartEntry * e = pkg.partEntry(i);
		printf("part %u: type %.4s flags 0x%x offset %u size %u\n", i, (char *)&e->type, e->flags, e->offset, e->size);
		DefGlobalVar(MakeSymbol("printDepth"), MAKEINT(argc > 2 ? atoi(argv[2]) : 3));
		PrintObject(pkg.partRef(i), 0); printf("\n");
	}
	return 0;
}
