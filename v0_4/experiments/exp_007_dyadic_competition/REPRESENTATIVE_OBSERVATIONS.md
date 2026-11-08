# EXP-007 — Two larvae competing for moving prey

## Post-hoc descriptions of fixed representatives

The numerical representatives 000, 007 and 015 were fixed before collection. The descriptions below were written after collection; they are illustrations, not additional endpoints or a selection rule. All cases remain in the paired estimates and playback. The JSON receipt retains the first matching transition and full individual outcome for each of these 12 C individuals.

| Case | Arm | Role | Captures | Exhaustion step | First peer visible | First verified peer contact | First peer-visible step with changed final action |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 000 | L | 1 | 4 | 378 | 14 | 110 | none observed |
| 000 | L | 2 | 19 | survived 1024 | 5 | 110 | 151 |
| 000 | D | 1 | 2 | 300 | 14 | 63 | none observed |
| 000 | D | 2 | 15 | 925 | 5 | 63 | none observed |
| 007 | L | 1 | 0 | 180 | 4 | 15 | none observed |
| 007 | L | 2 | 3 | 368 | 5 | 15 | none observed |
| 007 | D | 1 | 0 | 180 | 4 | 15 | none observed |
| 007 | D | 2 | 3 | 368 | 5 | 15 | none observed |
| 015 | L | 1 | 3 | 352 | 4 | 22 | 87 |
| 015 | L | 2 | 3 | 352 | 5 | 22 | 142 |
| 015 | D | 1 | 0 | 176 | 4 | 53 | none observed |
| 015 | D | 2 | 5 | 450 | 5 | 53 | none observed |

In case 000 L/C, role 1 exhausted at step 378 after four captures while role 2 survived after 19 captures. The pair mean therefore combines very different outcomes. In case 007, both C arms produced the same individual feeding and exhaustion results: role 1 had no captures and exhausted at 180; role 2 had three captures and exhausted at 368. Case 015 L/C ended with three captures per role and both exhausting at 352; D/C had zero and five captures, with exhaustion at 176 and 450.

## Surface, retrieval, command and realized movement

Case 000 L/C role 2 at step 151 had 14 first-surface peer bins and eight food bins. It retrieved value 0.119140625, giving approach probability 0.95. The same draw, 0.8262926253694963, would select reorientation under the neutral 0.75 rule, but selected approach with retrieval. Proposal authority issued a −20-degree turn and 0.2 forward command. Recorded body motion was −20 degrees, forward 0.1879385242 and lateral −0.0684040287 in the pre-turn body frame. There was no solver rejection and no capture that transition.

Case 015 L/C role 1 at step 87 had 18 peer bins, no food bins and four static bins. Retrieval reduced approach probability to 0.625; draw 0.715507064249784 changed the final proposal to reorientation. The body actually turned +20 degrees with zero translation, with no verified peer or static rejection. Role 2 at step 142 likewise retrieved, selected reorientation against the same-draw neutral fallback, and actually turned −20 degrees with zero translation and no solver rejection.

These examples link recorded surfaces, retrieval, final command and actual motion. A peer visible during retrieval does not establish that the peer supplied the retrieved cue or caused the choice. The retained controller has no partner identity, recognition or social rule. Verified blocking and visible surfaces are separate recorded quantities; proximity alone is not classified as contact.

First-event receipt: `C:\seed-world-model\v0_4\experiments\exp_007_dyadic_competition\results\e78bd8680c293214e40163882c6387fa2cac5c54f4f71c0ed7a084c03071bb20\representative_observations.json`
