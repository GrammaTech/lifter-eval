```shell
for file in lifter-eval/results/hello.*.rewritten;do $file; echo $? > ./lifter-eval/results/$(basename $file .rewritten).errno; done
for file in lifter-eval/results/nginx.*.rewritten;do $file -h; echo $? > ./lifter-eval/results/$(basename $file .rewritten).errno; done
for file in lifter-eval/results/sqlite.*.rewritten;do $file --version; echo $? > ./lifter-eval/results/$(basename $file .rewritten).errno; done
```


```shell
./list.sh -s ddisasm retrowrite zipr mctoll mcsema|tee >(column -t > ~/Desktop/lifter-eval-2021-07-23-size.txt)

awk 'NR==FNR {h[$1] = $0; next} {print $1, h[$1]}' ~/Desktop/lifter/lifter-eval-2021-07-23-size.txt by-size.txt|sed 's/∅/0/g' > ~/Desktop/size-by-size.data
```

```gnuplot
set terminal svg size 1800,600
set output '/Users/eschulte/Desktop/size-by-size.svg'
set title 'Rewritten Binary File Size by Original Binary Size'
set xtics font ", 4"
set xtics rotate by 45 right
set style data points

plot '/Users/eschulte/Desktop/size-by-size.data' using 3:xticlabel(1) title 'ddisasm', '' using 4 title 'retrowrite', '' using 5 title 'zipr', '' using 6 title 'mctoll', '' using 7 title 'mcsema' ps 0.25
```
