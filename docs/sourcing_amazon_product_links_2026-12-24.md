# Preferred Amazon product layout for sourcing links

Sourcing links already used Amazon's `/dp/<ASIN>` path, but Amazon redirected
the operator's Forza Horizon link to `/clp/<ASIN>`. The operator supplied a
preferred `/dp/` URL with `plpRedirect=mhFallback&ref=clp_hp_h_pc&th=1`.

Added those exact parameters to sourcing opportunity image links, inline Open
links and adjudication evidence links. Updated the existing adjudication URL
assertion; the adjudication component contract test passed. The production
Docker/Next.js build and TypeScript check passed.

Clean isolated commit `0de64ebfb220` contains only the four sourcing link/test
lines. Deployed with `scripts/deploy-web.ps1` to `mbop-web-task:267`, image
`sha256:e77985ee227a2c8fe4ed873ad7ba5b7446b57ace8045cbb0504eafd38a80b5a4`.
Production browser inspection confirmed the Forza Horizon image link now
includes the exact requested fallback parameters. The existing open tab still
had the previous client build; refresh is needed for its inline Open link.
Browser input was detected during verification, so further refresh input was
left to the operator. Keepa extension behavior itself was not tested.
Final ECS verification showed revision 267 as the sole PRIMARY deployment,
rollout state COMPLETED, with one running web task.
