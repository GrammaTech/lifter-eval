set -e

cp $1 $1.int
/libfilter/app/libfilter_main $1.int
mv $1.int $2
