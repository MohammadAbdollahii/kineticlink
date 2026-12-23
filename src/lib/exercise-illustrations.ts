// Curated illustration matches from the CC0 and RepDB sources.
// RepDB assets are kept separate in a curated manifest so their licensing/provenance stays explicit.
import { REPDB_EXERCISE_ILLUSTRATIONS } from "./repdb-exercise-illustrations";

export interface ExerciseIllustrationFrame {
  position: string;
  src: string;
}

export interface ExerciseIllustration {
  englishName: string;
  localName: string;
  aliases: string[];
  sourceId: string;
  frames: ExerciseIllustrationFrame[];
  primaryMuscles: string[];
  secondaryMuscles: string[];
  /** Omitted for the CC0 collection; present for RepDB free-tier artwork. */
  source?: "repdb";
}

const OPEN_EXERCISE_ILLUSTRATIONS: ExerciseIllustration[] = [
  {
    "englishName": "Barbell Bench Press",
    "localName": "پرس سینه هالتر",
    "aliases": [
      "flat bench press"
    ],
    "sourceId": "bench-press",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/barbell-bench-press-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/barbell-bench-press-end.webp"
      }
    ],
    "primaryMuscles": [
      "chest",
      "triceps"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Dumbbell Bench Press",
    "localName": "پرس سینه دمبل",
    "aliases": [
      "db press",
      "dumbbell bench press"
    ],
    "sourceId": "dumbbell-chest-press",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/dumbbell-bench-press-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/dumbbell-bench-press-end.webp"
      }
    ],
    "primaryMuscles": [
      "chest",
      "triceps"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Incline Dumbbell Press",
    "localName": "پرس بالاسینه دمبل",
    "aliases": [
      "incline db press"
    ],
    "sourceId": "incline-dumbbell-press",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/incline-dumbbell-press-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/incline-dumbbell-press-end.webp"
      }
    ],
    "primaryMuscles": [
      "chest",
      "triceps"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Machine Chest Press",
    "localName": "پرس سینه دستگاه",
    "aliases": [
      "chest press"
    ],
    "sourceId": "chest-press-machine",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/machine-chest-press-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/machine-chest-press-end.webp"
      }
    ],
    "primaryMuscles": [
      "chest",
      "triceps"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Dumbbell Chest Fly",
    "localName": "فلای دمبل",
    "aliases": [
      "dumbbell chest fly",
      "dumbbell flyes"
    ],
    "sourceId": "dumbbell-fly",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/dumbbell-chest-fly-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/dumbbell-chest-fly-end.webp"
      }
    ],
    "primaryMuscles": [
      "chest"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Push-Up",
    "localName": "شنا سوئدی",
    "aliases": [
      "pushup",
      "press-up"
    ],
    "sourceId": "push-up",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/push-up-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/push-up-end.webp"
      }
    ],
    "primaryMuscles": [
      "chest",
      "triceps"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Kneeling Push-Up",
    "localName": "شنا روی زانو",
    "aliases": [
      "kneeling push-up"
    ],
    "sourceId": "knee-push-up",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/kneeling-push-up-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/kneeling-push-up-end.webp"
      }
    ],
    "primaryMuscles": [
      "chest",
      "triceps"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Close-Grip Push-Up",
    "localName": "شنا دست جمع",
    "aliases": [
      "close-grip push-up"
    ],
    "sourceId": "diamond-push-up",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/close-grip-push-up-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/close-grip-push-up-end.webp"
      }
    ],
    "primaryMuscles": [
      "chest",
      "triceps"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Smith Machine Bench Press",
    "localName": "پرس سینه اسمیت",
    "aliases": [],
    "sourceId": "smith-machine-bench-press",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/smith-machine-bench-press-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/smith-machine-bench-press-end.webp"
      }
    ],
    "primaryMuscles": [
      "chest",
      "triceps"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Dumbbell Pullover",
    "localName": "پول‌اور دمبل",
    "aliases": [],
    "sourceId": "dumbbell-pullover",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/dumbbell-pullover-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/dumbbell-pullover-end.webp"
      }
    ],
    "primaryMuscles": [
      "lats",
      "chest"
    ],
    "secondaryMuscles": [
      "triceps"
    ]
  },
  {
    "englishName": "Wide-Grip Pull-Up",
    "localName": "بارفیکس دست باز",
    "aliases": [],
    "sourceId": "wide-grip-pull-up",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/wide-grip-pull-up-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/wide-grip-pull-up-end.webp"
      }
    ],
    "primaryMuscles": [
      "lats",
      "back"
    ],
    "secondaryMuscles": [
      "biceps",
      "core"
    ]
  },
  {
    "englishName": "Chin-Up",
    "localName": "بارفیکس دست برعکس",
    "aliases": [
      "chinup"
    ],
    "sourceId": "chin-up",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/chin-up-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/chin-up-end.webp"
      }
    ],
    "primaryMuscles": [
      "lats",
      "back"
    ],
    "secondaryMuscles": [
      "biceps",
      "core"
    ]
  },
  {
    "englishName": "Wide-Grip Lat Pulldown",
    "localName": "لت سیم‌کش دست باز",
    "aliases": [
      "pulldown",
      "wide-grip lat pulldown"
    ],
    "sourceId": "lat-pulldown",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/wide-grip-lat-pulldown-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/wide-grip-lat-pulldown-end.webp"
      }
    ],
    "primaryMuscles": [
      "lats",
      "back"
    ],
    "secondaryMuscles": [
      "biceps",
      "core"
    ]
  },
  {
    "englishName": "Close-Grip Lat Pulldown",
    "localName": "لت سیم‌کش دست جمع",
    "aliases": [
      "v-bar pulldown"
    ],
    "sourceId": "close-grip-lat-pulldown",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/close-grip-lat-pulldown-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/close-grip-lat-pulldown-end.webp"
      }
    ],
    "primaryMuscles": [
      "lats",
      "back"
    ],
    "secondaryMuscles": [
      "biceps",
      "core"
    ]
  },
  {
    "englishName": "Pendlay Row",
    "localName": "پارویی پندلی",
    "aliases": [],
    "sourceId": "pendlay-row",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/pendlay-row-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/pendlay-row-end.webp"
      }
    ],
    "primaryMuscles": [
      "back",
      "lats"
    ],
    "secondaryMuscles": [
      "biceps",
      "traps"
    ]
  },
  {
    "englishName": "Chest-Supported Dumbbell Row",
    "localName": "پارویی دمبل روی نیمکت شیب‌دار",
    "aliases": [],
    "sourceId": "chest-supported-dumbbell-row",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/chest-supported-dumbbell-row-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/chest-supported-dumbbell-row-end.webp"
      }
    ],
    "primaryMuscles": [
      "back",
      "lats"
    ],
    "secondaryMuscles": [
      "biceps",
      "traps"
    ]
  },
  {
    "englishName": "Seated Cable Row",
    "localName": "قایقی سیم‌کش",
    "aliases": [
      "cable row",
      "seated row",
      "neutral-grip seated row",
      "v-bar row"
    ],
    "sourceId": "seated-cable-row",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/seated-cable-row-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/seated-cable-row-end.webp"
      }
    ],
    "primaryMuscles": [
      "back",
      "lats"
    ],
    "secondaryMuscles": [
      "biceps",
      "traps"
    ]
  },
  {
    "englishName": "T-Bar Row",
    "localName": "تی‌بار رو",
    "aliases": [],
    "sourceId": "t-bar-row",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/t-bar-row-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/t-bar-row-end.webp"
      }
    ],
    "primaryMuscles": [
      "back",
      "lats"
    ],
    "secondaryMuscles": [
      "biceps",
      "traps"
    ]
  },
  {
    "englishName": "Conventional Deadlift",
    "localName": "ددلیفت کلاسیک",
    "aliases": [
      "conventional deadlift"
    ],
    "sourceId": "deadlift",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/conventional-deadlift-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/conventional-deadlift-end.webp"
      }
    ],
    "primaryMuscles": [
      "glutes",
      "hamstrings"
    ],
    "secondaryMuscles": [
      "lower_back",
      "core"
    ]
  },
  {
    "englishName": "Back Extension",
    "localName": "بک اکستنشن",
    "aliases": [
      "hyperextension"
    ],
    "sourceId": "back-extensions",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/back-extension-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/back-extension-end.webp"
      }
    ],
    "primaryMuscles": [
      "lower_back",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Arnold Press",
    "localName": "آرنولد پرس",
    "aliases": [],
    "sourceId": "arnold-press",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/arnold-press-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/arnold-press-end.webp"
      }
    ],
    "primaryMuscles": [
      "shoulders",
      "triceps"
    ],
    "secondaryMuscles": [
      "core",
      "chest"
    ]
  },
  {
    "englishName": "Machine Lateral Raise",
    "localName": "نشر جانب دستگاه",
    "aliases": [],
    "sourceId": "machine-lateral-raise",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/machine-lateral-raise-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/machine-lateral-raise-end.webp"
      }
    ],
    "primaryMuscles": [
      "shoulders"
    ],
    "secondaryMuscles": []
  },
  {
    "englishName": "Plate Front Raise",
    "localName": "نشر جلو صفحه",
    "aliases": [
      "disc front raise",
      "weight plate raise"
    ],
    "sourceId": "plate-front-raise",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/plate-front-raise-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/plate-front-raise-end.webp"
      }
    ],
    "primaryMuscles": [
      "shoulders"
    ],
    "secondaryMuscles": [
      "core"
    ]
  },
  {
    "englishName": "Reverse Pec Deck",
    "localName": "فلای معکوس دستگاه",
    "aliases": [
      "reverse machine fly"
    ],
    "sourceId": "reverse-pec-deck",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/reverse-pec-deck-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/reverse-pec-deck-end.webp"
      }
    ],
    "primaryMuscles": [
      "shoulders",
      "traps"
    ],
    "secondaryMuscles": [
      "back"
    ]
  },
  {
    "englishName": "Band External Rotation",
    "localName": "چرخش خارجی شانه با کش",
    "aliases": [
      "band shoulder external rotation",
      "rotator cuff band external rotation"
    ],
    "sourceId": "band-external-rotation",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/band-external-rotation-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/band-external-rotation-end.webp"
      }
    ],
    "primaryMuscles": [
      "shoulders"
    ],
    "secondaryMuscles": []
  },
  {
    "englishName": "Dumbbell Shrug",
    "localName": "شراگ دمبل",
    "aliases": [],
    "sourceId": "dumbbell-shrug",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/dumbbell-shrug-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/dumbbell-shrug-end.webp"
      }
    ],
    "primaryMuscles": [
      "traps"
    ],
    "secondaryMuscles": []
  },
  {
    "englishName": "Standing Barbell Curl",
    "localName": "جلو بازو هالتر ایستاده",
    "aliases": [
      "bb curl",
      "standing barbell curl"
    ],
    "sourceId": "barbell-curl",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/standing-barbell-curl-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/standing-barbell-curl-end.webp"
      }
    ],
    "primaryMuscles": [
      "biceps"
    ],
    "secondaryMuscles": [
      "forearms"
    ]
  },
  {
    "englishName": "EZ-Bar Curl",
    "localName": "جلو بازو EZ",
    "aliases": [],
    "sourceId": "ez-bar-curl",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/ez-bar-curl-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/ez-bar-curl-end.webp"
      }
    ],
    "primaryMuscles": [
      "biceps"
    ],
    "secondaryMuscles": [
      "forearms"
    ]
  },
  {
    "englishName": "Alternating Dumbbell Curl",
    "localName": "جلو بازو دمبل تناوبی",
    "aliases": [],
    "sourceId": "alternating-dumbbell-curl",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/alternating-dumbbell-curl-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/alternating-dumbbell-curl-end.webp"
      }
    ],
    "primaryMuscles": [
      "biceps"
    ],
    "secondaryMuscles": [
      "forearms"
    ]
  },
  {
    "englishName": "Incline Dumbbell Curl",
    "localName": "جلو بازو دمبل روی میز شیب‌دار",
    "aliases": [],
    "sourceId": "incline-dumbbell-curl",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/incline-dumbbell-curl-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/incline-dumbbell-curl-end.webp"
      }
    ],
    "primaryMuscles": [
      "biceps"
    ],
    "secondaryMuscles": [
      "forearms"
    ]
  },
  {
    "englishName": "Cross-Body Hammer Curl",
    "localName": "هامر کرل ضربدری",
    "aliases": [],
    "sourceId": "cross-body-hammer-curl",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/cross-body-hammer-curl-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/cross-body-hammer-curl-end.webp"
      }
    ],
    "primaryMuscles": [
      "biceps"
    ],
    "secondaryMuscles": [
      "forearms"
    ]
  },
  {
    "englishName": "Preacher Curl",
    "localName": "جلو بازو لاری",
    "aliases": [
      "ez bar preacher curl"
    ],
    "sourceId": "preacher-curl",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/preacher-curl-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/preacher-curl-end.webp"
      }
    ],
    "primaryMuscles": [
      "biceps"
    ],
    "secondaryMuscles": [
      "forearms"
    ]
  },
  {
    "englishName": "Concentration Curl",
    "localName": "جلو بازو تمرکزی",
    "aliases": [],
    "sourceId": "concentration-curl",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/concentration-curl-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/concentration-curl-end.webp"
      }
    ],
    "primaryMuscles": [
      "biceps"
    ],
    "secondaryMuscles": [
      "forearms"
    ]
  },
  {
    "englishName": "Wrist Curl",
    "localName": "مچ‌کِرل",
    "aliases": [],
    "sourceId": "wrist-curl",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/wrist-curl-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/wrist-curl-end.webp"
      }
    ],
    "primaryMuscles": [
      "forearms"
    ],
    "secondaryMuscles": []
  },
  {
    "englishName": "Close-Grip Bench Press",
    "localName": "پرس سینه دست جمع",
    "aliases": [],
    "sourceId": "close-grip-bench-press",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/close-grip-bench-press-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/close-grip-bench-press-end.webp"
      }
    ],
    "primaryMuscles": [
      "chest",
      "triceps"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Barbell Back Squat",
    "localName": "اسکات هالتر پشت",
    "aliases": [
      "back squat",
      "barbell squat"
    ],
    "sourceId": "squat",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/barbell-back-squat-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/barbell-back-squat-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Front Squat",
    "localName": "فرانت اسکات",
    "aliases": [],
    "sourceId": "front-squat",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/front-squat-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/front-squat-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Goblet Squat",
    "localName": "گابلت اسکات",
    "aliases": [],
    "sourceId": "goblet-squat",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/goblet-squat-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/goblet-squat-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Box Squat",
    "localName": "اسکات باکس",
    "aliases": [
      "squat to bench",
      "chair squat"
    ],
    "sourceId": "box-squat",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/box-squat-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/box-squat-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Hack Squat",
    "localName": "هاک اسکات دستگاه",
    "aliases": [],
    "sourceId": "hack-squat",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/hack-squat-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/hack-squat-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Leg Press",
    "localName": "پرس پا",
    "aliases": [],
    "sourceId": "leg-press",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/leg-press-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/leg-press-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Bulgarian Split Squat",
    "localName": "اسپلیت اسکات بلغاری",
    "aliases": [
      "rear-foot-elevated split squat"
    ],
    "sourceId": "bulgarian-split-squat",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/bulgarian-split-squat-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/bulgarian-split-squat-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Walking Lunge",
    "localName": "لانج راه‌رفتنی",
    "aliases": [
      "weighted lunge",
      "walking lunge"
    ],
    "sourceId": "dumbbell-lunge",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/walking-lunge-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/walking-lunge-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Reverse Lunge",
    "localName": "لانج معکوس",
    "aliases": [
      "lunge",
      "bodyweight lunge"
    ],
    "sourceId": "reverse-lunge",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/reverse-lunge-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/reverse-lunge-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Dumbbell Step-Up",
    "localName": "استپ‌آپ",
    "aliases": [],
    "sourceId": "dumbbell-step-up",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/dumbbell-step-up-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/dumbbell-step-up-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Leg Extension",
    "localName": "جلو پا دستگاه",
    "aliases": [],
    "sourceId": "leg-extension",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/leg-extension-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/leg-extension-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": []
  },
  {
    "englishName": "Bodyweight Squat",
    "localName": "اسکات وزن بدن",
    "aliases": [
      "air squat",
      "bodyweight-squats"
    ],
    "sourceId": "bodyweight-squat",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/bodyweight-squat-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/bodyweight-squat-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Smith Machine Squat",
    "localName": "اسکات اسمیت",
    "aliases": [],
    "sourceId": "smith-machine-squat",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/smith-machine-squat-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/smith-machine-squat-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Romanian Deadlift",
    "localName": "ددلیفت رومانیایی",
    "aliases": [
      "rdl",
      "stiff-leg deadlift"
    ],
    "sourceId": "romanian-deadlift",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/romanian-deadlift-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/romanian-deadlift-end.webp"
      }
    ],
    "primaryMuscles": [
      "glutes",
      "hamstrings"
    ],
    "secondaryMuscles": [
      "lower_back",
      "core"
    ]
  },
  {
    "englishName": "Stiff-Leg Deadlift",
    "localName": "ددلیفت پا صاف",
    "aliases": [
      "rdl",
      "stiff-leg deadlift"
    ],
    "sourceId": "romanian-deadlift",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/stiff-leg-deadlift-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/stiff-leg-deadlift-end.webp"
      }
    ],
    "primaryMuscles": [
      "glutes",
      "hamstrings"
    ],
    "secondaryMuscles": [
      "lower_back",
      "core"
    ]
  },
  {
    "englishName": "Lying Leg Curl",
    "localName": "پشت پا خوابیده",
    "aliases": [
      "lying leg curl",
      "hamstring curl"
    ],
    "sourceId": "leg-curl",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/lying-leg-curl-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/lying-leg-curl-end.webp"
      }
    ],
    "primaryMuscles": [
      "hamstrings"
    ],
    "secondaryMuscles": [
      "calves"
    ]
  },
  {
    "englishName": "Seated Leg Curl",
    "localName": "پشت پا نشسته",
    "aliases": [],
    "sourceId": "seated-leg-curl",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/seated-leg-curl-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/seated-leg-curl-end.webp"
      }
    ],
    "primaryMuscles": [
      "hamstrings"
    ],
    "secondaryMuscles": [
      "calves"
    ]
  },
  {
    "englishName": "Good Morning",
    "localName": "گود مورنینگ",
    "aliases": [],
    "sourceId": "good-morning",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/good-morning-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/good-morning-end.webp"
      }
    ],
    "primaryMuscles": [
      "glutes",
      "hamstrings"
    ],
    "secondaryMuscles": [
      "lower_back",
      "core"
    ]
  },
  {
    "englishName": "Barbell Hip Thrust",
    "localName": "هیپ تراست هالتر",
    "aliases": [
      "barbell hip thrust"
    ],
    "sourceId": "hip-thrusts",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/barbell-hip-thrust-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/barbell-hip-thrust-end.webp"
      }
    ],
    "primaryMuscles": [
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Glute Bridge",
    "localName": "پل باسن",
    "aliases": [
      "glute-bridges"
    ],
    "sourceId": "glute-bridge",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/glute-bridge-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/glute-bridge-end.webp"
      }
    ],
    "primaryMuscles": [
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Cable Pull-Through",
    "localName": "پول‌ترو سیم‌کش",
    "aliases": [],
    "sourceId": "cable-pull-through",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/cable-pull-through-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/cable-pull-through-end.webp"
      }
    ],
    "primaryMuscles": [
      "glutes",
      "hamstrings"
    ],
    "secondaryMuscles": [
      "lower_back",
      "core"
    ]
  },
  {
    "englishName": "Cable Glute Kickback",
    "localName": "کیک‌بک باسن سیم‌کش",
    "aliases": [],
    "sourceId": "cable-kickback",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/cable-glute-kickback-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/cable-glute-kickback-end.webp"
      }
    ],
    "primaryMuscles": [
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Frog Pump",
    "localName": "فراگ پامپ",
    "aliases": [
      "frog pump",
      "frog glute bridge"
    ],
    "sourceId": "frog-pumps",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/frog-pump-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/frog-pump-end.webp"
      }
    ],
    "primaryMuscles": [
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "core"
    ]
  },
  {
    "englishName": "Standing Calf Raise",
    "localName": "ساق پا ایستاده",
    "aliases": [
      "standing calf raise"
    ],
    "sourceId": "calf-raises",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/standing-calf-raise-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/standing-calf-raise-end.webp"
      }
    ],
    "primaryMuscles": [
      "calves"
    ],
    "secondaryMuscles": [
      "tibialis"
    ]
  },
  {
    "englishName": "Seated Calf Raise",
    "localName": "ساق پا نشسته",
    "aliases": [],
    "sourceId": "seated-calf-raise",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/seated-calf-raise-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/seated-calf-raise-end.webp"
      }
    ],
    "primaryMuscles": [
      "calves"
    ],
    "secondaryMuscles": [
      "tibialis"
    ]
  },
  {
    "englishName": "Leg Press Calf Raise",
    "localName": "ساق پا پرس",
    "aliases": [
      "calf press on leg press",
      "toe press"
    ],
    "sourceId": "leg-press-calf-raise",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/leg-press-calf-raise-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/leg-press-calf-raise-end.webp"
      }
    ],
    "primaryMuscles": [
      "calves"
    ],
    "secondaryMuscles": []
  },
  {
    "englishName": "Forearm Plank",
    "localName": "پلانک",
    "aliases": [
      "forearm plank"
    ],
    "sourceId": "plank",
    "frames": [
      {
        "position": "hold",
        "src": "/exercise-illustrations/forearm-plank-hold.webp"
      }
    ],
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [
      "obliques"
    ]
  },
  {
    "englishName": "Side Plank",
    "localName": "پلانک بغل",
    "aliases": [],
    "sourceId": "side-plank",
    "frames": [
      {
        "position": "hold",
        "src": "/exercise-illustrations/side-plank-hold.webp"
      }
    ],
    "primaryMuscles": [
      "obliques",
      "core"
    ],
    "secondaryMuscles": []
  },
  {
    "englishName": "Crunch",
    "localName": "کرانچ",
    "aliases": [],
    "sourceId": "crunches",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/crunch-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/crunch-end.webp"
      }
    ],
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [
      "obliques"
    ]
  },
  {
    "englishName": "Cable Crunch",
    "localName": "کرانچ سیم‌کش",
    "aliases": [],
    "sourceId": "cable-crunch",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/cable-crunch-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/cable-crunch-end.webp"
      }
    ],
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [
      "obliques"
    ]
  },
  {
    "englishName": "Reverse Crunch",
    "localName": "کرانچ معکوس",
    "aliases": [],
    "sourceId": "reverse-crunch",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/reverse-crunch-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/reverse-crunch-end.webp"
      }
    ],
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [
      "obliques"
    ]
  },
  {
    "englishName": "Hanging Knee Raise",
    "localName": "بالا آوردن زانو از میله",
    "aliases": [],
    "sourceId": "hanging-knee-raise",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/hanging-knee-raise-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/hanging-knee-raise-end.webp"
      }
    ],
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [
      "obliques"
    ]
  },
  {
    "englishName": "Hanging Leg Raise",
    "localName": "بالا آوردن پا از میله",
    "aliases": [],
    "sourceId": "hanging-leg-raise",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/hanging-leg-raise-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/hanging-leg-raise-end.webp"
      }
    ],
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [
      "obliques"
    ]
  },
  {
    "englishName": "Ab Wheel Rollout",
    "localName": "رول‌اوت چرخ شکم",
    "aliases": [],
    "sourceId": "ab-wheel-rollout",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/ab-wheel-rollout-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/ab-wheel-rollout-end.webp"
      }
    ],
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [
      "obliques"
    ]
  },
  {
    "englishName": "Russian Twist",
    "localName": "روشن توئیست",
    "aliases": [],
    "sourceId": "russian-twists",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/russian-twist-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/russian-twist-end.webp"
      }
    ],
    "primaryMuscles": [
      "obliques",
      "core"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Pallof Press",
    "localName": "پالوف پرس",
    "aliases": [],
    "sourceId": "pallof-press",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/pallof-press-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/pallof-press-end.webp"
      }
    ],
    "primaryMuscles": [
      "obliques",
      "core"
    ],
    "secondaryMuscles": [
      "shoulders"
    ]
  },
  {
    "englishName": "Dead Bug",
    "localName": "ددباگ",
    "aliases": [],
    "sourceId": "dead-bug",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/dead-bug-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/dead-bug-end.webp"
      }
    ],
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [
      "obliques"
    ]
  },
  {
    "englishName": "Bird Dog",
    "localName": "برد داگ",
    "aliases": [],
    "sourceId": "bird-dog",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/bird-dog-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/bird-dog-end.webp"
      }
    ],
    "primaryMuscles": [
      "core",
      "lower_back"
    ],
    "secondaryMuscles": [
      "glutes",
      "obliques"
    ]
  },
  {
    "englishName": "Bicycle Crunch",
    "localName": "بایسیکل کرانچ",
    "aliases": [],
    "sourceId": "bicycle-crunch",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/bicycle-crunch-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/bicycle-crunch-end.webp"
      }
    ],
    "primaryMuscles": [
      "obliques",
      "core"
    ],
    "secondaryMuscles": []
  },
  {
    "englishName": "Stationary Bike",
    "localName": "دوچرخه ثابت",
    "aliases": [
      "exercise bike",
      "upright bike",
      "indoor cycling",
      "exercise cycle"
    ],
    "sourceId": "stationary-bike",
    "frames": [
      {
        "position": "hold",
        "src": "/exercise-illustrations/stationary-bike-hold.webp"
      }
    ],
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [
      "glutes",
      "hamstrings",
      "calves"
    ]
  },
  {
    "englishName": "Elliptical Trainer",
    "localName": "الپتیکال",
    "aliases": [
      "elliptical trainer",
      "cross trainer",
      "elliptical machine"
    ],
    "sourceId": "elliptical",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/elliptical-trainer-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/elliptical-trainer-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings",
      "calves",
      "shoulders",
      "back"
    ]
  },
  {
    "englishName": "Jump Rope",
    "localName": "طناب‌زدن",
    "aliases": [
      "skipping",
      "skipping rope",
      "jump rope basic bounce"
    ],
    "sourceId": "jump-rope",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/jump-rope-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/jump-rope-end.webp"
      }
    ],
    "primaryMuscles": [
      "calves"
    ],
    "secondaryMuscles": [
      "quads",
      "core"
    ]
  },
  {
    "englishName": "Stair Climber",
    "localName": "استپ‌میل",
    "aliases": [
      "stair stepper",
      "stair machine"
    ],
    "sourceId": "stair-climber",
    "frames": [
      {
        "position": "hold",
        "src": "/exercise-illustrations/stair-climber-hold.webp"
      }
    ],
    "primaryMuscles": [
      "glutes",
      "quads"
    ],
    "secondaryMuscles": [
      "calves",
      "hamstrings"
    ]
  },
  {
    "englishName": "Air Bike",
    "localName": "ایربایک",
    "aliases": [
      "fan bike"
    ],
    "sourceId": "air-bike",
    "frames": [
      {
        "position": "hold",
        "src": "/exercise-illustrations/air-bike-hold.webp"
      }
    ],
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [
      "glutes",
      "hamstrings",
      "shoulders",
      "chest",
      "back"
    ]
  },
  {
    "englishName": "Mountain Climber",
    "localName": "مانتین کلایمر",
    "aliases": [],
    "sourceId": "mountain-climbers",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/mountain-climber-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/mountain-climber-end.webp"
      }
    ],
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [
      "obliques"
    ]
  },
  {
    "englishName": "Burpee",
    "localName": "برپی",
    "aliases": [],
    "sourceId": "burpees",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/burpee-start.webp"
      },
      {
        "position": "mid",
        "src": "/exercise-illustrations/burpee-mid.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/burpee-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes",
      "chest"
    ],
    "secondaryMuscles": [
      "core",
      "triceps"
    ]
  },
  {
    "englishName": "Jumping Jack",
    "localName": "جامپینگ جک",
    "aliases": [],
    "sourceId": "jumping-jacks",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/jumping-jack-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/jumping-jack-end.webp"
      }
    ],
    "primaryMuscles": [
      "calves",
      "shoulders"
    ],
    "secondaryMuscles": [
      "quads"
    ]
  },
  {
    "englishName": "Box Jump",
    "localName": "باکس جامپ",
    "aliases": [],
    "sourceId": "box-jump",
    "frames": [
      {
        "position": "start",
        "src": "/exercise-illustrations/box-jump-start.webp"
      },
      {
        "position": "end",
        "src": "/exercise-illustrations/box-jump-end.webp"
      }
    ],
    "primaryMuscles": [
      "quads",
      "glutes"
    ],
    "secondaryMuscles": [
      "calves"
    ]
  },
  {
    "englishName": "Wall Calf Stretch",
    "localName": "کشش ساق کنار دیوار",
    "aliases": [],
    "sourceId": "wall-calf-stretch",
    "frames": [
      {
        "position": "hold",
        "src": "/exercise-illustrations/wall-calf-stretch-hold.webp"
      }
    ],
    "primaryMuscles": [
      "calves"
    ],
    "secondaryMuscles": []
  }
];

export const EXERCISE_ILLUSTRATIONS: ExerciseIllustration[] = [
  ...OPEN_EXERCISE_ILLUSTRATIONS,
  ...REPDB_EXERCISE_ILLUSTRATIONS,
];

const MUSCLE_LABELS: Record<string, string> = {
  abductors: "دورکننده‌های ران",
  adductors: "نزدیک‌کننده‌های ران",
  anterior_deltoid: "سرشانهٔ جلویی",
  back: "پشت میانی",
  biceps_brachii: "جلو بازو",
  brachialis: "براکیالیس",
  biceps: "جلو بازو",
  calves: "ساق",
  chest: "سینه",
  core: "میان‌تنه",
  erector_spinae: "راست‌کننده‌های ستون فقرات",
  forearm_extensors: "بازکننده‌های ساعد",
  forearm_flexors: "خم‌کننده‌های ساعد",
  forearms: "ساعد",
  gastrocnemius: "ساق (دوقلو)",
  gluteus_maximus: "سرینی بزرگ",
  gluteus_medius: "سرینی میانی",
  glutes: "باسن",
  hamstrings: "همسترینگ",
  hip_flexors: "خم‌کننده‌های لگن",
  infraspinatus_teres_minor: "روتاتور کاف",
  lats: "زیربغل",
  lateral_deltoid: "سرشانهٔ میانی",
  latissimus_dorsi: "زیربغل",
  lower_back: "پشت پایین",
  obliques: "مورب شکمی",
  pectoralis_major: "سینه",
  posterior_deltoid: "سرشانهٔ پشتی",
  quads: "چهارسر ران",
  quadriceps: "چهارسر ران",
  rectus_abdominis: "راست شکمی",
  rhomboids: "لوزی‌های پشت",
  serratus_anterior: "دندانه‌ای قدامی",
  shoulders: "سرشانه",
  soleus: "نعلی",
  tibialis: "جلوی ساق",
  tibialis_anterior: "جلوی ساق",
  trapezius: "کول",
  traps: "کول",
  transverse_abdominis: "عرضی شکم",
  triceps: "پشت بازو",
  triceps_brachii: "پشت بازو",
};

function normalizeExerciseName(value: string): string {
  return value.normalize("NFKC").trim().toLocaleLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
}

const BY_NAME = new Map<string, ExerciseIllustration>();
for (const illustration of EXERCISE_ILLUSTRATIONS) {
  // Only index the app's own canonical names; upstream aliases can be ambiguous across variants.
  for (const name of [illustration.englishName, illustration.localName]) {
    BY_NAME.set(normalizeExerciseName(name), illustration);
  }
}

export function getExerciseIllustration(
  englishName?: string | null,
  name?: string | null
): ExerciseIllustration | null {
  for (const candidate of [englishName, name]) {
    if (!candidate) continue;
    const illustration = BY_NAME.get(normalizeExerciseName(candidate));
    if (illustration) return illustration;
  }
  return null;
}

export function getMuscleLabel(key: string): string {
  return MUSCLE_LABELS[key] || key.replaceAll("_", " ");
}
