FROM ubuntu:20.04 as bloaty
RUN apt-get update && apt-get install -y opam camlp4-extra git 
RUN opam init -a --disable-sandboxing
RUN opam install -y deriving ocamlfind parmap batteries ocamlbuild  
RUN git clone https://github.com/s3team/uroboros.git
WORKDIR "/uroboros/src"
RUN eval $(opam env) && ./build 
