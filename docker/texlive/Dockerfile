FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    texlive-luatex texlive-latex-extra texlive-lang-french texlive-science \
    texlive-metapost texlive-plain-generic \
    && rm -rf /var/lib/apt/lists/* \
    && kpsewhich ProfCollege.sty && kpsewhich ProfLycee.sty && kpsewhich french.ldf \
    && cd /tmp \
    && for package in ProfCollege ProfLycee; do \
        printf '%s\n' '\documentclass{article}' '\usepackage[french]{babel}' \
            "\\usepackage{$package}" '\begin{document}' 'Égalité : $1/2=2/4$.' \
            '\end{document}' > controle.tex; \
        lualatex --no-shell-escape --halt-on-error --interaction=nonstopmode controle.tex || exit 1; \
        test -s controle.pdf || exit 1; \
        rm controle.tex controle.pdf controle.log controle.aux; \
    done
WORKDIR /fiche
ENTRYPOINT ["lualatex", "--no-shell-escape", "--halt-on-error", "--interaction=nonstopmode"]
