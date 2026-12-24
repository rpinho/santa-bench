# Round 3 referee report: santa_forensics_v3 (N = 57)

**All four Round 2 requirements are met.** Two text errors remain on the plate image. They fall outside the four requirements, but should be fixed before posting.

## 1. Hard cut count: PASS
- The JSON gives 14/57 (24.6%) with exactly these IDs: 3, 9, 11, 12, 13, 14, 21, 22, 25, 26, 27, 29, 36, 37.
- Clips 1, 28, 40, 45 and 54 are unflagged, and each has a reason in `manual_cut_exclusions`.
- I stripped the derived cut and pose-flag fields from a temp copy and rebuilt them with 07b from the raw videos. All 57 clips matched.
- The five exclusions rest on my Round 2 visual review, which I did not repeat.

## 2. Jury re-run: PASS

| Condition | NOT_REAL | Mean P, recomputed | Max P |
|---|---|---|---|
| Blind | 12/12 | 0.001675%, rounds to 0.0017% | 0.01% |
| Unblinded | 12/12 | 0.010175%, rounds to 0.0102% | 0.1% |

- Several jurors quote 14/57 or 24.6%, so they saw the corrected count.
- None of the excluded clips is among the six top cuts that the prompt script draws from the current JSON.

## 3. Drafts, voiceover and videos: PASS
- **Drafts:** the required wording and the 0.0017% figure are present, with zero em dashes.
- **Voiceover:** a speech-to-text pass on the 16:9 video's audio matches the script, apart from minor transcription errors. "Zero percent real" is acceptable rounding.
- **Videos:** sampled frames from both formats show 44/57, 14/57 and 0.0017%.

## 4. Script 07b and receipt: PASS
- Two consecutive runs on a temp copy kept `peak_to_median_change_gt10x` at 39/57. Both outputs were byte-identical to the released JSON.
- `benchmark_receipt.json` now cites 14 verified hard cuts and the near-monochrome test.

## Plate fixes before posting (not blocking)
`reply_1` attaches the plate, so these would be public:
1. **False jury claim.** The plate lists "44/57 fail near-monochrome test" among the "Top cited tells". No juror cites it in either condition. The 44/57 they cite is the person detection count, which happens to be the same number.
2. **Old infrared wording.** Panel B says 44 clips "fail true IR criteria". This should read "fail a near-monochrome test", because the pixel test cannot identify native infrared.

## Limits
- The jury prompt already describes the figures as "ordinary costumed adults" and the sleighs as CGI. The vote shows agreement with the dossier, not independent review of the footage.
- The 14 is a count of confirmed cuts. I did not search the unflagged clips for missed ones.

VERDICT: ACCEPT
