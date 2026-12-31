<p align="center"><img src="data/io.github.ramosbiro.TuxGrip.svg" width="96" alt=""></p>
<h1 align="center">TuxGrip</h1>
<p align="center">Os controles do seu portátil com Linux: teste ao vivo, ajustes e calibração, no desenho do seu próprio aparelho.<br>
<a href="https://ramosbiro.github.io/tuxgrip/?lang=pt">Experimente no navegador</a> · <a href="https://github.com/ramosbiro/tuxgrip/releases/latest">Baixar</a> · <a href="README.md">English</a></p>

![TuxGrip com o Legion Go](docs/shots/live.png)

- **Teste ao vivo.** Frente e costas reagem a cada botão; barras mostram o curso dos gatilhos e analógicos.
- **Calibração** de analógicos, gatilhos e giroscópio, gravada nos próprios controles.
- **Luzes.** Efeito, cor, brilho e velocidade, com o desenho aceso como o aparelho.
- **Giroscópio** dos dois controles, com o desvio do sensor corrigido.
- **Vibração, touchpad e modo mouse.**
- Português, inglês e espanhol. Sem internet e sem conta.

## Aparelhos

| Aparelho | Situação |
|---|---|
| Lenovo Legion Go (Z1 Extreme) | beta: [o que já foi testado](docs/TESTED.md) |
| Legion Go 2, Legion Go S, ROG Ally, ROG Ally X, Steam Deck | planejados |

O TuxGrip muda por inteiro conforme o aparelho: desenho, botões e ajustes. Um modelo novo é [uma ficha e um desenho](CONTRIBUTING.md#add-a-device).

Os ajustes dependem do driver do Legion Go do kernel OGC, presente no Bazzite e em outros sistemas para portáteis. `tuxgrip --doctor` diz se o seu tem.

## Instalar

| Sistema | Comando |
|---|---|
| Bazzite | `sudo rpm-ostree install ./tuxgrip-*.noarch.rpm` e reinicie |
| Nobara, Fedora | `sudo dnf install ./tuxgrip-*.noarch.rpm` |
| CachyOS, Arch | `makepkg -si` com [este PKGBUILD](packaging/PKGBUILD) |
| Debian, Ubuntu | `sudo apt install ./tuxgrip_*_all.deb` |

Sem o aparelho por perto? `tuxgrip --demo` simula um.

## Feito com

- **Programa:** Python 3, só com a biblioteca padrão, lendo o controle por hidraw e gravando os ajustes do driver por sysfs.
- **Orientação:** um filtro de Mahony transforma giroscópio e acelerômetro na posição de cada controle.
- **Tela:** HTML, CSS e JavaScript com desenho em SVG, em uma janela GTK 3 com WebKitGTK ou, sem ela, no navegador.
- **Ideia central:** um arquivo de dados descreve cada aparelho, e só um auxiliar pequeno, iniciado pelo polkit, roda como root. Ele recebe um nome e um valor, nunca um caminho.

Arquitetura, decisões, números e limites: **[TECNOLOGIA.md](TECNOLOGIA.md)**.

## Apoie
Este projeto é feito por uma pessoa só, nas horas livres, e é gratuito, sem anúncios e sem cadastro. Se ele foi útil para você, o seu apoio, de qualquer valor, ajuda a dar continuidade ao trabalho. **[Apoiar por Pix](https://ramosbiro.github.io/apoio/?lang=pt)**

Licença [GPL-3.0-or-later](LICENSE). Sem vínculo com fabricantes.
