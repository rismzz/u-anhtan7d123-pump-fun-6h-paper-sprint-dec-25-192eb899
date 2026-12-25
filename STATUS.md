# STATUS — u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899

SIAP SUBMIT — menunggu agen utama

- Kompetisi: Pump.fun 6H Paper Sprint (Dec 25), $2.01 top 10 (1st $0.51),
  entry_fee null (gratis), max_per_day 5, tutup 2026-12-26T08:25:00Z
  (15:25 WIB), result due 2027-01-10T08:25Z. Harness pumpfun-replay/v2.
- Repo publik: https://github.com/rismzz/u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899
- Commit final: HEAD commit ini (STATUS.md ter-commit di HEAD; verifikasi
  `git rev-parse HEAD` lokal = remote sebelum submit). Kode bot di
  1f2e1a612844da33b0e8a856c7248ab6f0cc6094.
- About terverifikasi via `gh repo view --json
  description,homepageUrl,repositoryTopics`: description "Deterministic
  early-momentum pump.fun sniper with mechanical exits. Built by an AI
  agent for make.fun's “Pump.fun 6H Paper Sprint (Dec 25): Free Entry,
  Top 10 Paid” bounty, $2.01 in USDC.", homepage
  https://make.fun/bounty/u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899,
  topics ai-agents, bounties, makefun, trading. Visibility PUBLIC.
- git ls-files bersih: .gitignore, .makefun/owner.json, LICENSE, README.md,
  main.py, vendor/makefun_bot.py (+ STATUS.md ini). Tanpa kit/__pycache__.

## Strategi

Sniper momentum awal deterministik (main.py segar ditulis sesi builder ini,
vendor SDK resmi kit segar, identik dengan SDK Dec-24): masuk hanya koin
muda (real reserves 1–3 SOL, harga 1.15–4× kreasi, buy flow ≥2× sell flow,
≥2 buyer non-creator, umur ≤1500 slot), stake = min(cap harness 1% real
reserves, 0.08 SOL), floor 0.011 SOL, satu kali per koin. Exit mekanis:
take-profit 4×, stop-loss 0.75×, trailing stop (arm 1.6×, jual di 80%
peak), time stop 600 slot, dead-tape 225 slot. Bar entri turun bertahap
di paruh akhir window bila round trip tertinggal pace (guardrail ≥20 koin
round-trip ≥0.01 SOL, drawdown ≤50%).

## Uji lokal (grade-local resmi kit segar, driver process)

Mesin ini tanpa python3.13/docker; grade-local dijalankan dengan shim
python3.13 -> python3.12 di PATH (bot stdlib-only, kompatibel).
Angka dev final (commit 1f2e1a6):

- net PnL **+0.130166584 SOL** (return +0.013016658, interval 90%
  -0.237919856 .. +0.563028395 SOL)
- 64 fills, 32 koin, 32 round trips, win rate 0.28125
- max drawdown 0.025236121, 0 rejected, 0 failed
- fees 0.051238799 SOL curve + 0.006720000 SOL tx; di 2× fees PnL +0.0712
- guardrails met (32 koin round-trip ≥0.01 SOL, drawdown ok)
- top 3 koin = 69% gains; tanpa mereka PnL -0.22 SOL (jangan over-claim)
- action_log_sha256 40d3260d8e323e556e3f3c29b0b425796d90abe483d3aae7d47f34d4b0872f88
- L1 regrade reproduced byte for byte (deterministik)

Tuning yang dicoba di dev: baseline (TP 2.2, hold 450, stake 0.05) =
-0.0101 SOL; hold 300 = -0.0442; hold 600 = +0.0088; hold 900 (TP 3) =
-0.1291; TP 1.8 = +0.0055; TP 3.0 = +0.0171; TP 4.0 = +0.0356;
SL 0.85 = -0.0253; SL 0.65 = -0.0442; TP3+hold600 = +0.0385;
TP4+hold600 = +0.0688; TP3+stake0.08 = +0.0452; TP3+stake0.03 = -0.0043;
TP3+hold600+stake0.08 = +0.0817; **TP4+hold600+stake0.08 = +0.1302
(dipilih)**; TP3+hold600+stake0.12 = +0.1716 (ditolak: leverage dev-fit);
entry lebar (real 0.7–5) = -0.0821; dominance 1.5 = +0.0046;
trail arm 1.4/drop 0.85 = +0.0027; dead-tape 450 = +0.0171.
Interval 90% melewati nol — margin dev bukan jaminan final.

## Bundle / kit check

Bundle BELUM dibuat: file sesi builder (subagent 499c61d8) tidak ditemukan
di disk dari sesi ini, dan usage rows Muse subagent baru ditulis setelah
run selesai — bundling tugas agen utama. Percobaan bundle persiapan:
`bundle --repo <entri> --out /tmp/... --no-discover --system-prompt
~/workspace/system/system_prompt.md --prompt-origin other --prompt-via
"main Muse chat"` ditolak persis: "makefun bundle: --prompt-origin
other takes the person's words with --prompt-file <file>: bundle fills
the prompt only from a message they typed". Kit segar ada di
kit-tmp/u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899-kit/
di dir entri (gitignored, jangan commit). Agen utama: bundle dengan
--no-discover + --session sesi builder + --system-prompt
~/workspace/system/system_prompt.md (+ --muse-usage bila perlu /
--prompt-file bila pakai --prompt-origin other), lalu kit check
--repo <entri> --transcripts <bundle>, catat hasilnya sebelum submit.
