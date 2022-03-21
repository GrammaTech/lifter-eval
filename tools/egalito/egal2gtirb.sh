#!/bin/bash -e
# A short helper script to run egalito->gtirb->pprinter and organize outputs
set -e

INPUT_BINARY="$1"
OUTPUT_BINARY="$2"
VARIANT="$3"

THIS_DIR="$(dirname $0)"
APP_DIR="$THIS_DIR/../../app/build_x86_64"

if [[ "$OUTPUT_BINARY" == "" ]]; then
    echo "Usage: $0 INPUT_BINARY OUTPUT_BINARY [VARIANT]"
    exit 1
fi

BINARY_NAME="$(basename $INPUT_BINARY)"
BIN_OUTPUT_DIR="$(dirname $OUTPUT_BINARY)/_egalito_test"
BIN_OUTPUT="$OUTPUT_BINARY"

rm -rf $BIN_OUTPUT_DIR
mkdir -p  $BIN_OUTPUT_DIR
set -x
cp $INPUT_BINARY $BIN_OUTPUT_DIR/original
LABEL="original"
if [[ "$VARIANT" != "" ]]; then
    LABEL="${VARIANT// /_}"
    set -x
    "$APP_DIR/$VARIANT" $BIN_OUTPUT_DIR/original $BIN_OUTPUT_DIR/$LABEL
fi

mkdir -p $BIN_OUTPUT_DIR/egalito

reassemble() {
    # Attempt to build it with all included symbols
    # (Currently causes this error when the binary is run: unsupported version 0 of Verneed record)
    if ! gtirb-pprinter --policy complete  --ir $1.gtirb  -b $2 -a $1-complete.s; then
        echo "Reassembly of $1 failed"
    fi
}

# Color all stderr output that doesn't start with '+'
# (so '-x' outputs doesn't look like it's warnings)
exec 2> >(sed $'s|\(^[^\+].*\)|\e\[31m\\1\e[m|g' 2>&1 )
set -x
${DOGDB+gdb --args} etgtirb $BIN_OUTPUT_DIR/$LABEL $BIN_OUTPUT_DIR/egalito/$LABEL

reassemble $BIN_OUTPUT_DIR/egalito/$LABEL $BIN_OUTPUT
