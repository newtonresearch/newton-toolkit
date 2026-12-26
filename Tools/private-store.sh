#!/bin/bash
# Run one of the helper tools (bin/<tool>) with a private, throwaway Newton store,
# so it never touches the store NTX, NCX and MessagePad share
# (~/Library/Application Support/Newton/Internal). The framework often cannot
# reopen a store that a killed or crashed process left behind, so sharing it
# would risk hanging the next NCX or NTX launch.
# The framework's garbage-collector chatter is filtered out of the output.
tool="$(dirname "$0")/bin/$(basename "$0")"
home=$(mktemp -d "${TMPDIR:-/tmp}/newton-tool.XXXXXX")
trap 'rm -rf "$home"' EXIT
CFFIXED_USER_HOME="$home" "$tool" "$@" 2>&1 |
	grep -vE '^\[ GC!|^#0x.* locked|^total [0-9]+, free|scripts: bytecode|^frames [0-9]|^arrays [0-9]|^binaries [0-9]|^OT: [0-9]'
exit "${PIPESTATUS[0]}"
