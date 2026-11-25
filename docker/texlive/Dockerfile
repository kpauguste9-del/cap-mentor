FROM debian:trixie-slim
ADD --checksum=sha256:dc0df9192cdb088eb7bca42753128b0c464e61836f02b1fe5dc994c528a51ea4 https://ctan.math.illinois.edu/systems/texlive/tlnet/archive/fontawesome5.tar.xz /tmp/fontawesome5.tar.xz
RUN apt-get update && apt-get install -y --no-install-recommends \
    texlive-luatex texlive-latex-extra texlive-lang-french texlive-science \
    texlive-metapost texlive-plain-generic xz-utils \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /usr/local/share/texmf \
    && tar -xJf /tmp/fontawesome5.tar.xz -C /usr/local/share/texmf \
    && rm /tmp/fontawesome5.tar.xz \
    && mktexlsr \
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
