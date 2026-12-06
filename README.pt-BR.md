<div align="center">
  <img src="docs/assets/motum_logo.webp" alt="Logo do Motum" width="112" />

  <h1>Motum Media</h1>

  <p>
    <strong>Biblioteca curada de fotos em WebP, metadados de atribuição de licença e pipeline de manifesto para o Motum.</strong>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Status-Fase%20Inicial-7F52FF?style=flat-square" alt="Status: Fase Inicial" />
    <img src="https://img.shields.io/badge/Formato-WebP-4285F4?style=flat-square" alt="WebP" />
    <img src="https://img.shields.io/badge/Scripts-Python%203-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3" />
    <img src="https://img.shields.io/badge/Licença%20Scripts-Apache--2.0-3DDC84?style=flat-square" alt="Apache-2.0" />
  </p>

  <p>
    <a href="README.md">English</a> · <strong>Português (BR)</strong>
  </p>
</div>

---

## Visão Geral

O **Motum Media** armazena as fotos otimizadas de veículos, os créditos de licença por arquivo e os scripts de geração de manifesto do [Motum](https://github.com/EuFellipeLima/motum-app-android). Os dados técnicos ficam no [`motum-db`](https://github.com/EuFellipeLima/motum-db); este repositório cuida exclusivamente das imagens.

> **Status:** Fase inicial. A estrutura de diretórios e a receita de conversão podem evoluir conforme os primeiros conjuntos de fotos entram no catálogo.

### Por que um Repositório Separado

* Fotos são pesadas e mudam em um ritmo próprio. Mantê-las fora do `motum-db` mantém o pacote do banco leve e o histórico do Git limpo.
* Toda foto exige licença verificada e atribuição de autoria. Este repositório centraliza esse controle e revisão.
* Os arquivos são servidos a partir de um bucket com CDN, e não pelo Git, permitindo que o app carregue imagens sob demanda e faça cache local.

---

## Como Funciona

1. As fotos ficam versionadas aqui em WebP, organizadas exatamente pelos mesmos IDs usados no `motum-db`.
2. O script `scripts/build_manifest.py` valida, calcula os hashes (SHA-256) e gera o `manifest.json`.
3. O conteúdo de `images/` é publicado em um bucket Cloudflare R2 servido em `img.felima.dev`.
4. Com as fotos no ar, uma release deste repo anexa o `manifest.json` como asset. A release do `motum-db` empacota esse arquivo dentro do `motum_db.zip` como `images.json`.
5. O app Android importa o manifesto junto com o banco e passa a carregar e cachear as fotos sob demanda via Coil 3.

As fotos só chegam ao app na próxima release do `motum-db`, garantindo que o manifesto nunca aponte para uma imagem que ainda não está online.

---

## Estrutura

```text
images/                          ← raiz do bucket
├── vehicles/<brand_id>/<model_id>/<generation_id>/
│   ├── full/<angle>.webp
│   ├── thumb/front_34.webp      ← miniatura de capa, usada em listas
│   ├── credits.json
│   └── packs/<pack_id>/
│       ├── full/<angle>.webp
│       └── credits.json
├── engines/<brand_id>/<family_id>/<engine_id>/full/main.webp
└── platforms/<brand_id>/<platform_id>/full/main.webp
scripts/
└── build_manifest.py
manifest.json                    ← gerado automaticamente, não editar à mão

```

Os IDs seguem o mesmo padrão do `motum-db` (ex: `vw_gol_g5`), em `snake_case` minúsculo, sem espaços ou acentos.

---

## Ângulos

| Grupo | Ângulo | Descrição |
| --- | --- | --- |
| Exterior | `front_34` | Três-quartos dianteiro *(capa padrão recomendada)* |
| Exterior | `rear_34` | Três-quartos traseiro |
| Exterior | `side` | Perfil lateral completo |
| Exterior | `front` | Frente reta |
| Exterior | `rear` | Traseira reta |
| Interior | `interior_cockpit` | Visão ampla do painel, console central e multimídia (do banco traseiro ou porta do passageiro) |
| Interior | `interior_steering_wheel` | Detalhe do volante e painel de instrumentos |
| Interior | `interior_seats` | Bancos dianteiros ou espaço traseiro |
| Carga e mecânica | `trunk` | Porta-malas / área de carga |
| Carga e mecânica | `frunk` | Porta-malas dianteiro (quando aplicável) |
| Carga e mecânica | `engine_bay` | Cofre do motor com capô aberto |

**Nenhum ângulo é obrigatório** — conseguir fotos automotivas com licença adequada é difícil. O `front_34` é **recomendado** como capa padrão, e qualquer outro ângulo disponível é um bônus bem-vindo. O nome do arquivo segue o ângulo (`front_34.webp`), mas o `manifest.json` é a fonte de verdade.

---

## Fotos por Geração, Packs para Exceções

Por padrão, as fotos pertencem a uma geração e todas as suas versões (trims) as utilizam. Quando uma versão tem visual diferente (3 portas vs. 5 portas, séries especiais, acabamento exclusivo), um **pack** dentro daquela geração guarda apenas as fotos que mudam, e o manifesto indica quais trims o utilizam.

Para cada ângulo de uma versão, o app usa a foto do pack se existir e cai na foto da geração caso contrário. Ângulos que dependem da carroceria (`side`, `*_34`, `front`, `rear`) não são herdados por padrão, evitando exibir um 5 portas numa versão 3 portas. Packs herdam apenas o que não muda com a carroceria, como interior e cofre do motor.

---

## Receita de Imagem

| Variante | Uso | Largura Máx. | Formato |
| --- | --- | --- | --- |
| `full` | Carrossel, ficha técnica, comparador | 1600 px | WebP, lossy, qualidade 80 |
| `thumb` | Listas (capa `front_34`) | 480 px | WebP, lossy, qualidade 80 |

Metadados (EXIF) são removidos. Arquivos nunca são sobrescritos após publicados: uma foto atualizada recebe um novo hash, e o app gerencia o cache por ele.

### Convertendo uma Foto

Instale o `cwebp` (Fedora: `libwebp-tools`; Ubuntu/Debian: `webp`; macOS: `brew install webp`). Depois, na pasta da imagem original:

```bash
# full (carrossel, ficha, comparador)
cwebp -q 80 -m 6 -resize 1600 0 -metadata none input.jpg -o front_34.webp

# thumb (listas, capa front_34)
cwebp -q 80 -m 6 -resize 480 0 -metadata none input.jpg -o front_34.webp

```

Notas:

* A imagem original deve ter pelo menos 1600 px de largura para o `cwebp` não fazer *upscale*.
* Verifique a orientação após converter. Se sair rotacionada, normalize antes (ex: `magick input.jpg -auto-orient fixed.jpg`).
* Versões diferentes do `cwebp` podem gerar bytes ligeiramente diferentes — rode `cwebp -version` e informe no pull request.

---

## Créditos e Licenças

Cada foto registra autor, licença, URL da licença e URL da fonte no `credits.json` ao lado dela. O app exibe essa atribuição diretamente no visualizador de fotos.

```json
{
  "front_34": {
    "author": "Jane Doe",
    "license": "CC BY-SA 4.0",
    "license_url": "[https://creativecommons.org/licenses/by-sa/4.0/](https://creativecommons.org/licenses/by-sa/4.0/)",
    "source_url": "[https://commons.wikimedia.org/wiki/File:Example.jpg](https://commons.wikimedia.org/wiki/File:Example.jpg)"
  }
}

```

* **Aceitas:** CC0, domínio público, CC BY, CC BY-SA ou fotos próprias do mantenedor.
* **Não aceitas:** NC, ND ou qualquer material sem licença clara que permita redistribuição. Na dúvida, a foto não entra.

### Diretrizes de Foto (Rascunho)

* Dê preferência ao lado esquerdo do carro. Não espelhe fotos.
* Sem marcas d'água ou filtros/edições pesadas que alterem o veículo.
* Fundos limpos ajudam, mas uma foto nítida e fiel vale mais que um fundo vazio.

---

## Repositórios Relacionados

| Repositório | Finalidade | Licença |
| --- | --- | --- |
| **[motum-app-android](https://github.com/EuFellipeLima/motum-app-android)** | Cliente Android nativo | Source-available |
| **[motum-db](https://github.com/EuFellipeLima/motum-db)** | Base de dados verificada de veículos, motores e plataformas | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) |
| **motum-media** *(este repo)* | Pipeline de imagens e manifestos de fotos de veículos | Scripts: [Apache-2.0](https://www.google.com/search?q=LICENSE) · Fotos: licença individual por arquivo |

---

## Roadmap

* [x] Primeiro conjunto piloto (`audi_a3_8v`) e gerador inicial de manifesto (`build_manifest.py`)
* [ ] Scripts de conversão e validação
* [ ] Publicação no bucket e cabeçalhos de cache
* [ ] Fluxo de release alimentando o `motum-db`
* [ ] Guia de contribuição e template de pull request

---

## Licença

* **Scripts:** Apache License 2.0 — veja [`LICENSE`](https://www.google.com/search?q=LICENSE).
* **Fotos:** Não cobertas pela Apache-2.0. Cada foto mantém sua licença própria indicada no `credits.json`. Versões redimensionadas e convertidas são distribuídas sob a mesma licença da original (por exemplo, uma foto CC BY-SA continua CC BY-SA).
* **Manifesto:** Metadados gerados e empacotados no Motum Database, licenciado sob [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
