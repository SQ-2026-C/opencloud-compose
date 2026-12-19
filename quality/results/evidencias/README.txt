Capturas de evidencia de QS-1 (rendimiento) y QS-2 (seguridad), Entrega 4, Equipo C.
Renderizadas del contenido real de los archivos en opencloud-compose/quality/results/.

QS-1 (rama entrega-4/baseline, salvo la táctica)
  qs1-01-resultado.png      qs1/k6-1.txt            20 usuarios: PASA, p95 338,5 ms
  qs1-02-diagnostico.png    qs1-v50-before/stats-1.csv  oc-identity ~350-577 % (argon2id por solicitud)
  qs1-03-tactica.png        qs1-v50-tactic/k6-1.txt     50 usuarios con caché: PASA, p95 88 ms

QS-2
  qs2-01-fail.png           qs2/run-1/verdict.txt       sin táctica: FALLA
  qs2-02-attempts.png       qs2/run-1/attempts.csv      el intento 1001 obtiene el archivo
  qs2-06-exploit.png        exploit reproducible con curl
  qs2-03-pass.png           qs2/tactic-1/verdict.txt    con la táctica (rate limit): PASA
  qs2-04-attempts.png       qs2/tactic-1/attempts.csv   desde el intento 89: 429
  qs2-05-disponibilidad.png qs2/availability-*/         usuario de otra IP: 6,78 s -> 0,26 s

Las de la táctica de QS-2 (03, 04, 05) provienen de la rama entrega-4/qs2-rate-limit.
