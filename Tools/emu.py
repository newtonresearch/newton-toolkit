#!/usr/bin/env python3
"""Drive a headless Einstein emulator from the command line, for scripted
install / run / inspect / screenshot cycles.

  emu.py start [--window] [--cold] [--state NAME]
                                         boot; --window shows the emulator in a window
                                         you can watch and use (otherwise headless, and
                                         states/headless-base.state is restored if present)
  emu.py stop [--save NAME]              quit, optionally saving a state first
  emu.py status
  emu.py ns 'code'                       evaluate NewtonScript, print the result
  emu.py nsfile file.newtonscript        same, from a file
  emu.py install pkg.newtonpkg           install (replacing an installed copy)
  emu.py remove 'Package Name'
  emu.py open '|App:SIG|' / close '|App:SIG|'
  emu.py tap X Y [X Y ...]               tap the screen (320x480 portrait coordinates)
  emu.py stroke X Y X Y [...]            draw through the points with the pen down
  emu.py shot out.png                    screenshot
  emu.py save NAME                       save a state to states/NAME.state
  emu.py log [-n N]                      the guest log (Print/Write output)
  emu.py raw 'command'                   send any console command (see Einstein's help)

Locations (override with environment variables):
  EINSTEIN      Einstein binary, default ../../Einstein/build/headless/Einstein
  EINSTEIN_APP  windowed Einstein, default ../../Einstein/build/fltk/Einstein.app
  EMU_ROM_DIR   folder with 717006.aif and 717006.rex, default ../../roms/2000
  EMU_HOME      emulator data (flash, logs, states), default ../../emu
"""
import os, re, signal, struct, subprocess, sys, time

TOOLS = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(TOOLS, '..', '..'))
EINSTEIN = os.environ.get('EINSTEIN', os.path.join(WORKSPACE, 'Einstein', 'build', 'headless', 'Einstein'))
EINSTEIN_APP = os.environ.get('EINSTEIN_APP', os.path.join(WORKSPACE, 'Einstein', 'build', 'fltk', 'Einstein.app'))
ROM_DIR = os.environ.get('EMU_ROM_DIR', os.path.join(WORKSPACE, 'roms', '2000'))
HOME = os.environ.get('EMU_HOME', os.path.join(WORKSPACE, 'emu'))
MACHINE = os.environ.get('EMU_MACHINE', '717006')
REX = os.environ.get('EMU_REX', os.path.join(WORKSPACE, 'Einstein', '_Data_', 'Einstein.rex'))

FIFO = os.path.join(HOME, 'cmd.fifo')
PIDFILE = os.path.join(HOME, 'einstein.pid')
GUESTLOG = os.path.join(HOME, 'guest.log')     # Einstein's log, including the Newton's Print/Write
CONSOLE = os.path.join(HOME, 'console.log')    # the console's own output
STATES = os.path.join(HOME, 'states')
TMP = os.path.join(HOME, 'tmp')
FLASH = os.path.join(HOME, 'flash')            # shared by both modes
# The windowed app keeps its settings under $HOME; it gets a private one, so
# the user's own Einstein settings are left alone.
WINDOW_HOME = os.path.join(HOME, 'window-home')
MODEFILE = os.path.join(HOME, 'mode')

def die(msg):
    sys.stderr.write('emu: %s\n' % msg)
    sys.exit(1)

# ---------------------------------------------------------------- process

def pid():
    try:
        p = int(open(PIDFILE).read())
        os.kill(p, 0)
        return p
    except (OSError, ValueError):
        return None

def send(line):
    if not pid():
        die('the emulator is not running (emu.py start)')
    fd = os.open(FIFO, os.O_WRONLY | os.O_NONBLOCK)
    try:
        os.write(fd, (line.rstrip('\n') + '\n').encode('utf-8'))
    finally:
        os.close(fd)

def link(src, name):
    dst = os.path.join(HOME, name)
    if not os.path.exists(src):
        die('missing %s' % src)
    if os.path.islink(dst) or os.path.exists(dst):
        os.remove(dst)
    os.symlink(src, dst)

def window_prefs():
    """Settings for the windowed app: its first machine ("Newton") uses our
    ROM and flash."""
    folder = os.path.join(WINDOW_HOME, 'Library', 'Preferences', 'robowerk.com')
    os.makedirs(folder, exist_ok=True)
    prefs = os.path.join(folder, 'einstein.prefs')
    if not os.path.exists(prefs):
        with open(prefs, 'w') as f:
            f.write('; FLTK preferences file format 1.0\n; vendor: robowerk.com\n; application: einstein\n\n'
                    '[.]\n\n[./ROM]\npath:%s\n\n[./Flash]\npath:%s\n' %
                    (os.path.join(ROM_DIR, MACHINE + '.aif'), FLASH))

def start_window(args):
    binary = os.path.join(EINSTEIN_APP, 'Contents', 'MacOS', 'Einstein')
    if not os.access(binary, os.X_OK):
        die('no windowed Einstein at %s; build it with: cmake --preset fltk && cmake --build --preset fltk' % EINSTEIN_APP)
    for d in (HOME, STATES, TMP):
        os.makedirs(d, exist_ok=True)
    window_prefs()
    for f in (GUESTLOG, CONSOLE):
        open(f, 'w').close()
    env = dict(os.environ, HOME=WINDOW_HOME)
    cmd = [binary, '--machine', 'Newton', '--control', FIFO, '--log-level=error,Guest=info']
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=open(CONSOLE, 'a'), stderr=open(GUESTLOG, 'a'),
                         cwd=HOME, env=env, start_new_session=True)
    open(PIDFILE, 'w').write(str(p.pid))
    open(MODEFILE, 'w').write('window')
    print('started the windowed Einstein, pid %d' % p.pid)
    t0 = time.time()
    if not wait_ready(args.timeout):
        die('no answer from the Newton after %ds; see %s' % (args.timeout, GUESTLOG))
    print('ready after %.1fs' % (time.time() - t0))
    if args.state:
        state = os.path.join(STATES, args.state + '.state')
        if not os.path.exists(state):
            die('no state %s' % state)
        send('restore ' + state)
        time.sleep(2)
        if not wait_ready(args.timeout):
            die('no answer after restoring %s' % state)
        print('restored %s' % os.path.basename(state))

def start(args):
    if pid():
        print('already running (pid %d)' % pid())
        return
    if args.window:
        return start_window(args)
    if not os.access(EINSTEIN, os.X_OK):
        die('no Einstein binary at %s; build it with: cmake --preset headless && cmake --build --preset headless' % EINSTEIN)
    for d in (HOME, STATES, TMP):
        os.makedirs(d, exist_ok=True)
    link(os.path.join(ROM_DIR, MACHINE + '.aif'), MACHINE + '.aif')
    link(os.path.join(ROM_DIR, MACHINE + '.rex'), MACHINE + '.rex')
    link(REX, 'Einstein.rex')
    if not os.path.exists(FIFO):
        os.mkfifo(FIFO)
    # The log goes to stderr, which is unbuffered (Einstein's --log file is only
    # flushed on errors), so the Newton's output can be read as it comes.
    cmd = [EINSTEIN, '--aif', '--machine=' + MACHINE, '--audio=null', '--serial=' + args.serial,
           '--log-level=error,Guest=info']
    if args.clock:
        cmd.append('--clock=' + args.clock)
    state = None
    if not args.cold:
        # the headless emulator can't load the window's states (its REx is a file,
        # the window's is built in, so the ROM checksum differs)
        state = os.path.join(STATES, (args.state or 'headless-base') + '.state')
        if not os.path.exists(state):
            if args.state:
                die('no state %s' % state)
            state = None
    if state:
        cmd.append('--restore=' + state)
    cmd.append(HOME)
    for f in (GUESTLOG, CONSOLE):
        open(f, 'w').close()
    # opened read-write, so the emulator never sees end-of-file between our commands
    stdin = os.open(FIFO, os.O_RDWR)
    p = subprocess.Popen(cmd, stdin=stdin, stdout=open(CONSOLE, 'a'), stderr=open(GUESTLOG, 'a'), cwd=HOME,
                         start_new_session=True)
    os.close(stdin)
    open(PIDFILE, 'w').write(str(p.pid))
    open(MODEFILE, 'w').write('headless')
    print('started pid %d%s' % (p.pid, ', restoring ' + os.path.basename(state) if state else ', cold boot'))
    t0 = time.time()
    if wait_ready(args.timeout):
        print('ready after %.1fs' % (time.time() - t0))
    else:
        die('no answer from the Newton after %ds; see %s and %s' % (args.timeout, GUESTLOG, CONSOLE))

def wait_ready(timeout):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not pid():
            die('the emulator exited; see %s' % CONSOLE)
        try:
            evaluate('"ready"', timeout=3, quiet=True)
            return True
        except TimeoutError:
            pass
        except OSError:
            time.sleep(0.5)   # the pipe has no reader yet
    return False

def stop(args):
    p = pid()
    if not p:
        print('not running')
        return
    if args.save:
        save_state(args.save)
    send('quit')
    # the windowed app puts the Newton to sleep before it quits
    for _ in range(300):
        if not pid():
            break
        time.sleep(0.1)
    else:
        os.kill(p, signal.SIGTERM)
        time.sleep(0.5)
    os.remove(PIDFILE)
    print('stopped')

def save_state(name):
    path = os.path.join(STATES, name + '.state')
    before = os.path.getmtime(path) if os.path.exists(path) else 0
    send('save ' + path)
    if not wait_file(path, before, 60):
        die('saving the state timed out')
    print('saved %s' % path)

def wait_file(path, before, timeout):
    """Wait until path is newer than before and its size has settled."""
    deadline = time.time() + timeout
    last = -1
    while time.time() < deadline:
        if os.path.exists(path) and os.path.getmtime(path) > before:
            size = os.path.getsize(path)
            if size == last and size > 0:
                return True
            last = size
        time.sleep(0.2)
    return False

# ---------------------------------------------------------------- NewtonScript

# A printer that, unlike the Newton's Print, shows frames and arrays in full
# (to a depth), so results and exceptions are readable on the Mac side.
REPR = r'''
local repr := nil;
repr := func(x, depth)
begin
	if x = nil then "nil"
	else if x = true then "true"
	else if IsString(x) then "\"" & x & "\""
	else if IsSymbol(x) then "'" & x
	else if IsInteger(x) then NumberStr(x)
	else if IsReal(x) then NumberStr(x)
	else if IsCharacter(x) then "$" & x
	else if IsFunction(x) then "<function, " & NumberStr(GetFunctionArgCount(x)) & " args>"
	else if IsArray(x) then
	begin
		if depth <= 0 then return "[...]";
		local s := "[";
		if ClassOf(x) <> 'array then s := s & ClassOf(x) & ": ";
		for i := 0 to Length(x) - 1 do
		begin
			if i >= 40 then begin s := s & ", ..."; break; end;
			if i > 0 then s := s & ", ";
			s := s & call repr with (x[i], depth - 1);
		end;
		s & "]";
	end
	else if IsFrame(x) then
	begin
		if depth <= 0 then return "{...}";
		local s := "{";
		local n := 0;
		foreach k, v in x do
		begin
			if n >= 40 then begin s := s & ", ..."; break; end;
			if n > 0 then s := s & ", ";
			if k = '_parent or k = '_proto or k = 'viewCObject then
				s := s & k & ": " & (if IsFrame(v) then "{...}" else call repr with (v, 0))
			else
				s := s & k & ": " & call repr with (v, depth - 1);
			n := n + 1;
		end;
		s & "}";
	end
	else if IsBinary(x) then "<" & ClassOf(x) & ", " & NumberStr(Length(x)) & " bytes>"
	else "<" & ClassOf(x) & ">";
end;
'''

def ns_string(code):
    out = ['"']
    for c in code:
        o = ord(c)
        if c == '\\': out.append('\\\\')
        elif c == '"': out.append('\\"')
        elif c in '\r\n': out.append('\\n')
        elif c == '\t': out.append('\\t')
        elif o < 32: out.append(' ')
        elif o > 126: out.append('\\u%04X\\u' % o)
        else: out.append(c)
    out.append('"')
    return ''.join(out)

LOGLINE = re.compile(r'^\d\d:\d\d:\d\d\.\d+ +\w+ +(\w+) (.*)$')
_seq = [int(time.time() * 1000) % 1000000]

def guest_lines(offset):
    """The guest's log lines written after offset, as (category, text)."""
    with open(GUESTLOG, 'rb') as f:
        f.seek(offset)
        data = f.read().decode('latin-1')
    lines = []
    for raw in data.split('\n'):
        m = LOGLINE.match(raw)
        if m:
            lines.append([m.group(1), m.group(2)])
        elif lines and raw:
            lines[-1][1] += '\n' + raw
    return lines

def evaluate(code, timeout=30, depth=4, quiet=False):
    """Evaluate NewtonScript on the Newton. Returns (output lines, result, exception)."""
    _seq[0] += 1
    tag = '@@emu%d' % _seq[0]
    program = 'begin\n%s\nlocal res := nil;\nlocal exc := nil;\n' \
        'try res := call Compile(%s) with ()\n' \
        'onexception |evt.ex| do exc := CurrentException();\n' \
        'if exc then Write("%s EXC " & call repr with (exc, 4))\n' \
        'else Write("%s RES " & call repr with (res, %d));\n' \
        'Write("%s END");\nnil;\nend\n' % (REPR, ns_string(code), tag, tag, depth, tag)
    path = os.path.join(TMP, 'eval.newtonscript')
    with open(path, 'w', encoding='latin-1') as f:
        f.write(program)
    offset = os.path.getsize(GUESTLOG)
    send('nsfile ' + path)
    deadline = time.time() + timeout
    while time.time() < deadline:
        lines = guest_lines(offset)
        if any(cat == 'Guest' and text.startswith(tag + ' END') for cat, text in lines):
            break
        time.sleep(0.05)
    else:
        raise TimeoutError
    output, result, exc = [], None, None
    for cat, text in lines:
        if cat != 'Guest':
            continue
        if text.startswith(tag + ' RES '):
            result = text[len(tag) + 5:]
        elif text.startswith(tag + ' EXC '):
            exc = text[len(tag) + 5:]
        elif text.startswith(tag + ' END'):
            break
        else:
            output.append(text)
    return output, result, exc

def run_ns(code, timeout):
    try:
        output, result, exc = evaluate(code, timeout=timeout)
    except TimeoutError:
        die('no answer after %ds (is a dialog open? try: emu.py shot /tmp/s.png)' % timeout)
    for line in output:
        print(line)
    if exc:
        print('exception: ' + exc)
        sys.exit(2)
    print(result)

# ---------------------------------------------------------------- packages

def package_name(path):
    d = open(path, 'rb').read()
    if d[:7] != b'package':
        die('%s is not a Newton package' % path)
    no, nl = struct.unpack_from('>HH', d, 24)
    nparts = struct.unpack_from('>I', d, 48)[0]
    base = 52 + 32 * nparts
    return d[base + no:base + no + nl].decode('utf-16-be').rstrip('\0')

def remove_package(name, quiet=False):
    _, result, exc = evaluate(
        'local r := GetPkgRef(%s, GetDefaultStore()); if r then begin SafeRemovePackage(r); true end' %
        ns_string(name), timeout=60)
    if exc:
        die('removing %s: %s' % (name, exc))
    if not quiet:
        print('removed' if result == 'true' else 'not installed')

def install(path, timeout):
    path = os.path.abspath(path)
    name = package_name(path)
    remove_package(name, quiet=True)
    send('install ' + path)
    # the Newton handles events in order, so this answers once the install is over
    _, result, exc = evaluate('GetPkgRef(%s, GetDefaultStore()) <> nil' % ns_string(name), timeout=timeout)
    if exc or result != 'true':
        die('%s did not install (%s)' % (name, exc or 'no package on the store'))
    print('installed %s' % name)

# ---------------------------------------------------------------- main

def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('start')
    s.add_argument('--window', action='store_true', help='show the emulator in a window')
    s.add_argument('--cold', action='store_true', help='boot from the flash, ignoring saved states')
    s.add_argument('--clock', metavar='YYYY-MM-DD', help='headless: start the Newton\'s clock at that date (for software that expires)')
    s.add_argument('--state', help='restore states/NAME.state (default: base, if it exists)')
    s.add_argument('--serial', default='null', help='null, or tcp:HOST:PORT to dock with NCX')
    s.add_argument('--timeout', type=int, default=120)
    s = sub.add_parser('stop'); s.add_argument('--save', metavar='NAME')
    sub.add_parser('status')
    s = sub.add_parser('ns'); s.add_argument('code'); s.add_argument('--timeout', type=int, default=30)
    s = sub.add_parser('nsfile'); s.add_argument('file'); s.add_argument('--timeout', type=int, default=30)
    s = sub.add_parser('install'); s.add_argument('package'); s.add_argument('--timeout', type=int, default=120)
    s = sub.add_parser('remove'); s.add_argument('name')
    s = sub.add_parser('open'); s.add_argument('app')
    s = sub.add_parser('close'); s.add_argument('app')
    s = sub.add_parser('tap'); s.add_argument('xy', nargs='+', type=int)
    s.add_argument('--delay', type=float, default=0.5, help='seconds after each tap')
    s = sub.add_parser('stroke'); s.add_argument('xy', nargs='+', type=int)
    s = sub.add_parser('shot'); s.add_argument('out')
    s = sub.add_parser('save'); s.add_argument('name')
    s = sub.add_parser('log'); s.add_argument('-n', type=int, default=40)
    s = sub.add_parser('raw'); s.add_argument('command')
    a = ap.parse_args()

    if a.cmd == 'start': start(a)
    elif a.cmd == 'stop': stop(a)
    elif a.cmd == 'status':
        print('running (pid %d), data in %s' % (pid(), HOME) if pid() else 'not running')
    elif a.cmd == 'ns': run_ns(a.code, a.timeout)
    elif a.cmd == 'nsfile': run_ns(open(a.file, encoding='utf-8').read(), a.timeout)
    elif a.cmd == 'install': install(a.package, a.timeout)
    elif a.cmd == 'remove': remove_package(a.name)
    elif a.cmd in ('open', 'close'):
        sym = a.app if a.app.startswith('|') else '|%s|' % a.app
        run_ns('local v := GetRoot().%s; if v then begin v:%s(); true end else "no such app"' %
               (sym, 'Open' if a.cmd == 'open' else 'Close'), 30)
    elif a.cmd == 'tap':
        if len(a.xy) % 2:
            die('tap takes X Y pairs')
        for i in range(0, len(a.xy), 2):
            send('tap %d %d' % (a.xy[i], a.xy[i + 1]))
            time.sleep(a.delay)
    elif a.cmd == 'stroke':
        if len(a.xy) < 4 or len(a.xy) % 2:
            die('stroke takes two or more X Y pairs')
        send('stroke ' + ' '.join(map(str, a.xy)))
    elif a.cmd == 'shot':
        out = os.path.abspath(a.out)
        before = os.path.getmtime(out) if os.path.exists(out) else 0
        send('screenshot ' + out)
        if not wait_file(out, before, 10):
            die('no screenshot')
        print(out)
    elif a.cmd == 'save': save_state(a.name)
    elif a.cmd == 'log':
        for cat, text in guest_lines(0)[-a.n:]:
            print(text if cat == 'Guest' else '[%s] %s' % (cat, text))
    elif a.cmd == 'raw': send(a.command)

if __name__ == '__main__':
    main()
