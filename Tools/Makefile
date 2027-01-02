# Helper tools linked against the NTK.framework bundled with Newton-Toolkit (../NTK.framework).
#   make            build nsoftool, ntkenv, pkgdump
# Each tool is built into bin/; ./<tool> runs it through private-store.sh, which
# gives it a private, throwaway Newton store so it never touches the shared one.
FW      := $(abspath ..)
CTX     := $(FW)/NTX/Context
CXXFLAGS = -std=gnu++17 -x objective-c++ -arch x86_64 -arch arm64 -DforNTK -F$(FW) -DNTX_CONTEXT='"$(CTX)"'
LDFLAGS  = -F$(FW) -framework NTK -framework Foundation -Wl,-rpath,$(FW)
TOOLS   := nsoftool ntkenv pkgdump
all: $(addprefix bin/,$(TOOLS)) $(TOOLS)
bin/%: %.mm
	@mkdir -p bin
	clang++ $(CXXFLAGS) $< $(LDFLAGS) -o $@
	install_name_tool -change @executable_path/../Frameworks/NTK.framework/Versions/A/NTK $(FW)/NTK.framework/Versions/A/NTK $@
$(TOOLS):
	ln -sf private-store.sh $@
clean:
	rm -rf bin $(TOOLS)
