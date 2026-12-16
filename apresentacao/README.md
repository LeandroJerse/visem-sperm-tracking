# Apresentação da defesa

Site estático (HTML, CSS e JavaScript, sem dependências) publicado no GitHub Pages pelo
workflow `.github/workflows/apresentacao-pages.yml`.

## Apresentar

| Tecla | Ação |
|---|---|
| → · espaço · PageDown | próximo slide |
| ← · PageUp | slide anterior |
| Home · End | primeiro · último |
| G + número | ir ao slide (ex.: G 2 5 para os vídeos) |
| N | notas do apresentador |
| F | tela cheia |

O endereço aceita `#n` para abrir direto no slide `n`. Para apresentar sem internet, sirva a pasta
com `.venv/Scripts/python.exe -m scripts.apresentacao.servir` (http://127.0.0.1:8766/): ele aceita
requisições de intervalo (Range), necessárias para sincronizar os vídeos ao trocar de sistema.
`python -m http.server` não aceita, e a sincronização falha. A fonte vem da Fontshare; sem internet,
o navegador usa uma fonte do sistema.

## Regenerar

Os números e vídeos vêm dos resultados salvos; nada é treinado de novo.

```powershell
.venv/Scripts/python.exe -m scripts.apresentacao.exportar_dados_tcc   # data/dados.js
.venv/Scripts/python.exe -m scripts.apresentacao.gerar_midias_tcc     # assets/video/
```

Vídeos: trechos de 6 s dos participantes 82 e 29, escolhidos por regra fixa antes da
renderização. Dados de origem: VISEM-Tracking (Thambawita et al., 2023).
