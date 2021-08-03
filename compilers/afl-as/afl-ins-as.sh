#!/bin/bash
#
# Run afl-as to assemble with AFL instrumentation.
#
SOURCE=$(readlink -f $1); shift
TARGET=$(readlink -f $1); shift
EXIT=0

sed 's/^\.text$/\t.text/' -i $SOURCE
sed 's/^\s\{1,\}/\t/' -i $SOURCE

AFL_AS_FORCE_INSTRUMENT=1 AFL_KEEP_ASSEMBLY=1 /usr/lib/afl/as $SOURCE
EXIT=$((EXIT + $?))
gcc a.out $@ -o $TARGET
EXIT=$((EXIT + $?))
rm a.out
exit $EXIT
