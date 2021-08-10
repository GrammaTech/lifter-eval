#!/bin/bash
#
# Usage: list.sh [OPTIONS] TOOL [TOOL...]
#  List the results of TOOLs against lifted binaries
#
# OPTIONS:
#   -s,--file-size ----- change in file size
#   -a,--asm-diff ------ count of different instructions
#   -p,--perf ---------- tool runtime and max memory
#   -f,--functional ---- functionality of binaries
#   -d NAME ------------ directory name
#                        (default: results)
#
SCRIPT="$0"
help(){
    local HELP_TEXT=$(cat "$SCRIPT" \
        |sed '/^[^#]/q' \
        |tail -n +3 \
        |sed -e :a -e '/^\n*$/{$d;N;ba' -e '}' \
        |sed '$ d' \
        |cut -c3-)
    echo "$HELP_TEXT"
    exit 1
}

TYPE=reassemble
DIRECTORY=results

while [ $# -gt 0 ];do
    case $1 in
        -h|--help) help;;
        -s|--file-size) TYPE=size;;
        -a|--asm-diff) TYPE=asm;;
        -p|--perf) TYPE=perf;;
        -f|--functional) TYPE=functional;;
        -d) shift; DIRECTORY=$1;;
        (--) shift; break;;
        (-*) error "unrecognized option $1";;
        (*)  break;;
    esac
    shift
done
if [ -z $1 ];then
    help
fi

declare -a TOOLS
TOOLS=$@

function reassemble(){
    [ -f $rewritten ] && echo "✓"
}

function size(){
    [ -f $1 ] || return 1
    [ -f $2 ] || return 1
    local original_size=$(ls -ks $1|awk '{print $1}')
    local rewritten_size=$(ls -ks $2|awk '{print $1}')
    echo "($rewritten_size / $original_size)*100"|bc -l|cut -c-8
}

function asm(){
    [ -f $1 ] || return 1
    [ -f $2 ] || return 1
    # Get difference, remove colors, only diff lines, remove nops, count
    ./asm-diff -n -d " " -j .text -C $1 $2 -- \
        |grep "^\(<\|>\)" \
        |grep -vw "nop.*"|wc -l
}

function perf(){
    [ -f $1 ] || return 1
    local time=$1
    local memory=$(grep -i "Maximum resident set size" $time |awk '{print $6}')
    local user=$(grep -i "User time" $time|awk '{print $4}')
    local system=$(grep -i "System time" $time|awk '{print $4}')
    echo "$(echo "$user + $system"|bc -l)|$memory"
}

function functional(){
    [ -f $1 ] || return 1
    cat $1
}

echo -e "Binary\t${TOOLS}"
for original in ${DIRECTORY}/*.{nostrip,strip}.elf;do
    base=$(basename $original .elf)
    echo -ne "$base\t"
    for tool in $TOOLS;do
        rewritten=${DIRECTORY}/$base.$tool.rewritten
        case $TYPE in
            reassemble) VALUE=$(reassemble $rewritten || echo "∅");;
            size) VALUE=$(size $original $rewritten || echo "∅");;
            asm) VALUE=$(asm $original $rewritten || echo "∅");;
            perf) VALUE=$(perf ${DIRECTORY}/$base.$tool.*.time || echo "∅");;
            functional) VALUE=$(functional ${DIRECTORY}/$base.$tool.errno || echo "∅");;
        esac
        echo -ne "$VALUE\t"
    done
    echo ""
done
