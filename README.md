Binary Analysis and Rewriting Tool Evaluation
=============================================

See the wiki page(s) for detailed information.
- [Methodology](https://gitlab.com/groups/METIS/-/wikis/lifters/methodology)
- [Tools](https://gitlab.com/groups/METIS/-/wikis/lifters/tools)
- [Subjects](https://gitlab.com/groups/METIS/-/wikis/lifters/subjects)

# Linux binary corpus

## Ubuntu 16.04 binaries

Some of the binaries were not built for Ubuntu 16:
- No icx binaries. It was difficult to run an old icc executable that would run on Ubuntu 16.
- "asterisk": requires libjansson >= 2.11.
- "bitcoin": requires C++17 support.
- "filezilla": requires C++17 support.
- "gnome-calculator": new dependencies required.
- "libreoffice": new gcc/clang required.
- "poppler": gcc/clang compile errors.
- "samba": python version >= 3.6.0 required.
- "sipwitch": gcc/clang compile errors.
- "unrealircd": libargon2 required.
    
Partially built:    
- "mysql": gcc only
- "monero": gcc only and without -O0

## Ubuntu 20.04 binaries

Only PIE versions:
- "libzmq": dynamic library
- "lighttpd"
- "memcached"
- "openssh"
- "poppler": dynamic library
- "redis"


Partially built:    
- "libreoffice": only gcc/PIE without -O1 and clang/no-PIE
- "bind": only gcc/icx (clang compile error)
- "gnome-calculator" is gcc and PIE only
- "mysql": only gcc/clang without -Ofast (compile error)
- "bitcoin": no icx with -O1 and -O2 (link errors)
