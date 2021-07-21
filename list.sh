#!/bin/bash
#
#
#

declare -a TOOLS
TOOLS=$@

function assembled(){
    local original=$1
    local base=$(basename $original .elf)
    echo -ne "$base\t"
    for tool in $TOOLS;do
        if [ -f results/$base.$tool.rewritten ];then
            echo -ne "Assembled±$(blowup results/$base.elf results/$base.$tool.rewritten)"
            # echo -ne "±$(instruction_diff results/$base.elf results/$base.$tool.rewritten)"
            echo -ne "\t"
        else
            echo -ne "Failed\t"
        fi
    done
    echo ""
}

function blowup(){
    [ -f $1 ] || (echo "File '$1' is missing." >&2; exit 1;)
    [ -f $2 ] || (echo "File '$2' is missing." >&2; exit 1;)
    local original_size=$(ls -ks $1|awk '{print $1}')
    local rewritten_size=$(ls -ks $2|awk '{print $1}')
    echo "($rewritten_size / $original_size)*100"|bc -l|cut -c-8
}

function instruction_diff(){
    [ -f $1 ] || (echo "File '$1' is missing." >&2; exit 1;)
    [ -f $2 ] || (echo "File '$2' is missing." >&2; exit 1;)
    # Get difference, remove colors, only diff lines, remove nops, count
    ./asm-diff  -d '' -j .text -C $1 $2 \
        |sed -r "s/\x1B\[([0-9]{1,3}(;[0-9]{1,2})?)?[mGK]//g" \
        |grep "^\(<\|>\)" \
        |grep -vw "nop.*"|wc -l
}

(echo -e "Binary\t${TOOLS}"
 for binary in results/*.{nostrip,strip}.elf;do
     assembled $binary
 done|sort
)|column -t
