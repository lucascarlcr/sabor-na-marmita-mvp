# sabor-na-marmita-mvp
MVP Gestão Ágil de Pedidos e Insumos — Sabor Na Marmita (Python/Flask + SQLite, ODS 8)
# Gestão Ágil de Pedidos e Insumos — Sabor Na Marmita (MVP)

Aplicação web mobile-first desenvolvida como MVP na disciplina de **Projeto de Software** para apoiar a rotina operacional do microempreendimento **Sabor Na Marmita** (Vila Isabel, Rio de Janeiro — RJ), alinhada ao **ODS 8 (Meta 8.3 — Trabalho Decente e Crescimento Econômico)**.

## Objetivo do MVP
Centralizar em fluxo rápido e acessível para smartphone:
1. **Acesso autenticado** do operador (`RNF01`, `RNF02`).
2. **Cadastro de pedidos diretos** (WhatsApp/balcão) e **fila de preparo** por status (`RF01`, `RF02`).
3. **Consolidado diário** por item/tamanho e **alertas de estoque mínimo** de insumos críticos (`RF03`, `RF04`).

## Arquitetura e Tecnologias
- **Arquitetura:** Monolítica em Camadas (MVC)
- **Linguagem / Runtime:** Python 3.12+
- **Framework Web e Templates:** Flask + Jinja2
- **Persistência:** SQLAlchemy + SQLite 3 embarcado
- **Formulários e Segurança:** Flask-WTF / WTForms + Werkzeug Security (`PBKDF2-HMAC-SHA256`) + controles OWASP Top 10
- **Testes e CI:** `pytest` + GitHub Actions
- **Acessibilidade:** Interface mobile-first responsiva, áreas de toque >= 44x44 px, contraste alto, foco visível e alertas redundantes por ícone, texto e cor (`RNF04`).
