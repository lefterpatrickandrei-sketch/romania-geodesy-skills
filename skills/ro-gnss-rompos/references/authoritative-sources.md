# Authoritative sources: ro-gnss-rompos

Checked 2026-12-05. Items marked *volatile* change without notice.

| Topic | Source |
|---|---|
| Real-time products, caster, ports 2101/2105, mountpoints (*volatile*) | https://rompos.ro/en/services/real-time-products/ |
| Access steps, app.rompos.ro, ANCPI account, subscriptions | https://www.rompos.ro/index.php/en/f-a-q/rompos-f-a-q |
| Real-time accuracy ±2–3 cm, caster ports | https://www.rompos.ro/index.php/en |
| BeiDou in MSM5 products since 8 Mar 2024 | rompos.ro communications (rtk products tag) |
| User manual v1.50 (Jan 2022): RINEX and RTK services | https://rompos.ro/pdf/Manual_Utilizator_ROMPOS_v1.50_ian2022_web.pdf |
| Height accuracy ±5–7 cm using ROMPOS stations | FIG Working Week 2023, Păunescu, Mihalcea et al. (paper 12070) |
| ETRS89-ROU [ETRF2000] realization | https://epsg.io/11112 |
| ITRF2020 → ETRF2000 (EPSG:9989 → 7931 in PROJ), shift ≈ 1.06 m in București at 2026.9 | PROJ 9.8.1 run, 2026-12-05 |
| 14-parameter ITRFxx → ETRF2000 values used by `ppp_to_etrf2000.py` and its independent test | EUREF Technical Note 1 (Altamimi), as carried in EPSG; online check: https://epncb.oma.be/_productsservices/coord_trans/ |
| Controller Romanian grids (Emlid) | https://docs.emlid.com/reachrs2/reachview-3/countries/romania |
