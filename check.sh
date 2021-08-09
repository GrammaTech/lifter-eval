#!/bin/bash
#
# Check the evaluation binaries.
#
unset KEEP
if [ ! -z $1 ];then
    if [ $1 == "-k" ];then
        KEEP=yes
    else
        echo "Only valid argument is '-k'"
    fi
fi

function report(){
    echo "$1" >&2
    if [ -z $KEEP ];then exit 2;fi
}

echo "========================================================================"
echo "== PIE/No-PIE"
echo "========================================================================"
for elf in results/*.pie.elf;do
    if ! $(readelf -h $elf|grep Type|grep -qw DYN);then
        report "$elf is actually not PIE"
    fi
done
for elf in results/*.nopie.elf;do
    if ! $(readelf -h $elf|grep Type|grep -qw EXEC);then
        report "$elf is actually PIE"
    fi
done

echo "========================================================================"
echo "== Functionality of the originals"
echo "========================================================================"
for elf in results/*.elf;do
    BASE=results/$(basename $elf .elf)
    if [ -f $BASE.errno ];then
        if ! $(grep -q "^0$" $BASE.errno);then
            report "$BASE.elf has bad exit $(cat $BASE.errno)"
        fi
    else
        report "$BASE.errno does not exist"
    fi;
done
