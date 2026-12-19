# Translation experiments (experimental)

Owner: Shaimaa. Notebook: `notebooks/translation_experiments.ipynb` (Google Colab).
Method: corpus retrieval over MuMMy training records, tested on MuMMy test records.

## Conclusion
- Retrieval cannot translate unseen inscriptions: test sequences do not occur in the training records.
- Nearest-neighbour suggestions are rare and often wrong: similar sign sequences can give wrong names
  and wrong family relations (e.g. one son's name returned for another).
- The engine therefore labels neighbours as `uncertain`, never as a translation.
- A second experiment with a larger corpus (bbaw) answered more often, but used different data, so the
  two are not directly comparable.

## Cautions
- Character-overlap scores measure surface similarity, not correct meaning.
- Repeated formulae in the corpus can make retrieval look better than it is.
