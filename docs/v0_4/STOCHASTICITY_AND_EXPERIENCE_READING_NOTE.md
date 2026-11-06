# Stochasticity, experience and action selection

Date added: 2026-11-06 (America/Santiago)  
Status: conceptual reading note; in-depth review pending.

## Relevance to Seed

Raymond and Denis Noble's work on harnessing stochasticity offers a conceptual
reference for Seed's existing question about how acquired experience can influence
action selection. The connection concerns generating behavioral alternatives,
evaluating their consequences and retaining useful acquired preferences.

This is a later connection to an already documented architectural question,
not the origin of Seed's design or experimental validation of its mechanisms.
The [learning-authority note](LEARNING_AUTHORITY_AND_ZEBRAFISH_NOTE.md) and
[feeding and conditioning design registration](FEEDING_CONDITIONING_PREREGISTRATION.md)
remain the relevant records for the bounded next intervention.

## Suggested reading order

1. **Raymond Noble and Denis Noble (2018).**
   [Harnessing stochasticity: How do organisms make choices?](https://doi.org/10.1063/1.5039668)
   *Chaos*, 28, 106309. Published 9 October 2018.
   [Publisher full text](https://pubs.aip.org/aip/cha/article/28/10/106309/1051685/Harnessing-stochasticity-How-do-organisms-make).

   The authors propose that organisms can harness stochastic processes to generate
   possibilities and use a comparator to select responses suited to a challenge.
   Their extension from immune-system variation and selection to novel behavioral
   responses is explicitly speculative. Read this primary theoretical paper first.

2. **Denis Noble and Raymond Noble (2025).**
   [Water, not silicon, has to be the basis of true AI](https://iai.tv/articles/water-not-silicon-has-to-be-the-basis-of-true-ai-auid-3200).
   Institute of Art and Ideas, 17 June 2025.

   This essay advances the stronger position that human-like intelligence requires
   liquid-based computation. Its argument concerns stochasticity integrated across
   levels of biological organization, rather than merely adding random numbers.
   Treat the substrate claim as the authors' position to examine, not a finding
   established by Seed. Full access may require a subscription.

3. **Denis Noble.**
   [Consciousness is biology's biggest blunder](https://iai.tv/video/consciousness-is-biologys-biggest-blunder).
   Institute of Art and Ideas, talk; publication date not verified.

   The talk is the entry point for this reading note. Its full argument remains
   to be reviewed; the promotional description is not a substitute for that review.

## Architectural interpretation for Seed

As a design interpretation, exploration can expose an organism to alternative
actions, bodily consequences can provide evidence about those actions, and
acquired memory can influence later selection. Retention alone is insufficient
if the selector cannot act differently on relevant evidence.

In the completed EXP-005 reference, associative values rank approach candidates
without being able to reject every approach. This restriction, along with credit
assignment, perceptual aliasing and short retention, is already documented in the
learning-authority note. A negative net reserve change includes metabolism and
must not automatically become an instruction to avoid an object.

Here, acquired experience means retained changes from an organism's own
interaction history that can influence subsequent behavior. It does not assert
subjective experience or consciousness. Modeling a useful stochastic mechanism,
reproducing its biological substrate and establishing consciousness are distinct
claims.

Computing systems can incorporate physical sources of randomness; see the
[NIST account of experimentally generated quantum randomness](https://www.nist.gov/news-events/news/2018/04/nists-new-quantum-method-generates-really-random-numbers).
That fact addresses access to randomness, not the broader claim about biological
organization or consciousness. This note adopts no impossibility claim and makes
no claim that Seed reproduces those biological processes.

## Questions for the later reading

- Which proposed links between stochastic variation, comparison and behavior
  have direct experimental support, and which remain analogies or hypotheses?
- What would distinguish a useful action found by chance from a preference
  retained through experience and used in a later comparable situation?
- Which aspects of the argument depend on the physical substrate, and which
  can be investigated as functional relationships in a minimal simulation?

Adding this reference selects no algorithm, exploration rate or memory extension.
It changes no runtime, experimental endpoint, historical result or execution seal,
and starts no simulation. Any intervention remains subject to the existing
prospective feeding protocol requirements.
