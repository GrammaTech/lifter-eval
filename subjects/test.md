# Functional testing

## Already tested
- bitcoin
- lighttpd
- memcached
- nginx
- redis

## Assessment
- anope: no existing test suite and no answer why: https://forum.anope.org/index.php?topic=4427.0
- asterisk: external test suite: https://github.com/asterisk/testsuite. It seems like the test suite is relying on specific pre-existing asterisk configuration which is difficult to deduce without a full dive into asterisk.
- bind: nontrivial setup: bind/bin/tests/system/README. Uses `ip` or `ifconfig` to set up a apecific network. Cannot run in a docker container because ip/ifconfig fail with "operation is not permitted" (even when the container run with `--privileged` option).
- dnsmasq: external test suite, "not yet testing anything exceptional": https://github.com/InfrastructureServices/dnsmasq-tests
- filezilla: has unit tests, other than that "testing is done by using the software" (c) one of the authors: https://forum.filezilla-project.org/viewtopic.php?t=40096#p143979.
- gnome-calculator: has some tests in "gnome-calculator/tests", not documented and not obvious how to run them.
- leafnode: no functional tests, very old
- libreoffice: we are using only one binary/library - "libsofficeapp.so". It is not obvious if "make subsequentcheck" can be used to test the rewritten binary. https://wiki.documentfoundation.org/QA/Testing/Subsequenttests.
- libzmq: is a library. Has a test suite, it is not obvious if it runs against (rewritten) dynamic library.
- monero: nontrivial setup but seems plausible.
- mosh: nontrivial setup but seems plausible.
- mysql: fails at 15% at `clone.remote_dml_replace`. Other than that looks promising. `cd mysql/mysql-test && MTR_BINDIR=../build ./mysql-test-run.pl`. See https://dev.mysql.com/doc/dev/mysql-server/latest/PAGE_RUNNING_TESTCASES.html
- openssh: "make tests" does not work for some compiler options, other than that looks plausible.
- openvpn: nontrivial setup, requires custom configuration. See https://community.openvpn.net/openvpn/wiki/SettingUpBuildslave.
- pidgin: no functional tests
- pks: no functional tests, very old
- poppler: is a library. Has a test suite, it is not obvious if it runs against (rewritten) dynamic library.
- postfix: only one binary is used, no functional tests for that binary.
- proftpd: has a test suite, seems plausible: "make check".
- qmail: no functional tests, very old
- samba: has an extensive long-running test suite, has failures. It is not obvious if it runs against the rewritten binary. `waf configure  --enable-selftest &&  waf test`.
- sendmail: no functional tests.
- sipwitch: no functional tests.
- snort3: external test suite (demo): https://github.com/snort3/snort3_demo, seems plausible.
- sqlite: has an extensive test suite but does not test the binary itself (sqlite shell), see https://www.sqlite.org/testing.html. It seems possible to test the dynamic library using "SQLite Test Harness #3": https://sqlite.org/th3.html. Though access to this harness is restricted to the licensed users: https://www.sqlite.org/th3/doc/trunk/www/index.wiki.
- squid: no functional tests that run the binary itself.
- unrealrcd: external test suite: https://github.com/unrealircd/unrealircd-tests, seems plausible.
- vim: "make scripttests" runs vim scripting, fails but seems plausible.
- vlc: has unit tests and a very limited test for the final binary ("test/run_vlc.sh").
- zip: external test suite: https://github.com/pirat89/zip-tests, seems plausible.

Promising: libreoffice, libzmq, monero, mosh, mysql, openssh, poppler, proftpd, snort3, unrealrcd, vim, zip.
