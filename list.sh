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
            echo -ne "Assembled±$(blowup results/$base.elf results/$base.$tool.rewritten)\t"
        else
            echo -ne "Failed\t"
        fi
    done
    echo ""
}

function blowup(){
    local original_size=$(ls -ks $1|cut -d' ' -f1)
    local rewritten_size=$(ls -ks $2|cut -d' ' -f1)
    echo "($rewritten_size / $original_size)*100"|bc -l|cut -c-8
}

(echo -e "Binary\t${TOOLS}"
 for binary in results/*.{nostrip,strip}.elf;do
     assembled $binary
 done|sort
)|column -t
