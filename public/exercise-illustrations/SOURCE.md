# Exercise illustration assets

## Open Exercise Illustrations (CC0)

These source illustrations are from [Open Exercise Illustrations](https://github.com/hitmanrepo/open-exercise-illustrations), imported from upstream commit `2786aefa4b36a08faeca8114e0d1eb0af3ef6732`.

- License: [CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/); no attribution is required. The upstream license text is in `CC0-1.0.txt`.
- Included: 84 English-name/alias matches to the app's curated 136-exercise list (163 WebP frames).
- The upstream images are AI-generated and were not reviewed by a qualified coach or medical professional. Their form, equipment details, and muscle tags may be imperfect; they are illustrations, not medical or coaching advice.
- Primary and secondary muscle labels shown by the app come from the upstream metadata. The app's separate muscle-highlight view uses the existing local 3D WebP loop, whose target coloring is rendered by this project.

## RepDB free-tier images

- Source: [RepDB/exercise-dataset](https://github.com/RepDB/exercise-dataset), upstream revision `240f80216db18050f19d9cd8402ca126476d2b96`.
- Scope: 41 visually reviewed exercise matches and 76 WebP frames copied from the free `images/flat/` directory into `repdb/`. Source-to-app mappings and muscle labels are recorded in `src/lib/repdb-exercise-illustrations.ts`.
- Data and image terms: [RepDB Free Tier License](https://github.com/RepDB/exercise-dataset/blob/240f80216db18050f19d9cd8402ca126476d2b96/LICENSE-DATA.md). The MIT license for the viewer code does not cover these data or images.
- The license permits personal and commercial use inside an app at no cost, with visible attribution. The app displays the required linked credit, **Exercise data by RepDB (repdb.co)**, in the exercise gallery and on RepDB previews/details. The same credit is also in the README.
- The license prohibits republishing the dataset or a modified/derived dataset as a dataset, repository, or API. These files are only the curated subset used inside this application; no dataset/API is provided. No files from `premium-samples/` were used.
- Images were copied from `images/flat/` without using them as generative-AI input. Matches are curated by visible movement and equipment, not fuzzy name similarity: for example, the high-pulley, low-closing cable-fly frames are used for High Cable Crossover, while the visually unsuitable doorway-stretch image is left unmapped. A few entries show a close equipment variant (the unilateral straight-arm pulldown and kettlebell-loaded tibialis raise). Muscle labels follow RepDB's exercise metadata except where the app's exercise explicitly specifies a different emphasis (the glute-focused back-extension entry is tagged to match that target).
