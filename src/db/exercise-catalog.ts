export interface DefaultExercise {
  name: string;
  englishName: string;
  muscle: string;
  equipment: string;
  instructions: string;
}

// Movement names and short coaching cues are curated for the starter library.
// Video links are built as YouTube search links so they do not depend on a
// hard-coded, potentially removed third-party video ID.
export const DEFAULT_EXERCISES: DefaultExercise[] = [
  // سینه
  { name: "پرس سینه هالتر", englishName: "Barbell Bench Press", muscle: "سینه", equipment: "هالتر و نیمکت", instructions: "کتف‌ها را به نیمکت تکیه بده، مچ را صاف نگه دار و هالتر را کنترل‌شده پایین بیاور." },
  { name: "پرس سینه دمبل", englishName: "Dumbbell Bench Press", muscle: "سینه", equipment: "دمبل و نیمکت", instructions: "دمبل‌ها را بالای سینه نگه دار و بدون ضربه تا دامنهٔ راحت پایین ببر." },
  { name: "پرس بالاسینه هالتر", englishName: "Incline Barbell Bench Press", muscle: "سینه", equipment: "هالتر و نیمکت شیب‌دار", instructions: "شیب نیمکت را ملایم تنظیم کن و مسیر هالتر را به سمت بالای سینه هدایت کن." },
  { name: "پرس بالاسینه دمبل", englishName: "Incline Dumbbell Press", muscle: "سینه", equipment: "دمبل و نیمکت شیب‌دار", instructions: "کتف‌ها را ثابت نگه دار و دمبل‌ها را با کنترل در دو طرف سینه پایین بیاور." },
  { name: "پرس زیرسینه هالتر", englishName: "Decline Barbell Bench Press", muscle: "سینه", equipment: "هالتر و نیمکت زیرسینه", instructions: "پاها را محکم تثبیت کن و هالتر را با کنترل روی بخش پایینی سینه پایین بیاور." },
  { name: "پرس سینه دستگاه", englishName: "Machine Chest Press", muscle: "سینه", equipment: "دستگاه پرس سینه", instructions: "صندلی را طوری تنظیم کن که دستگیره‌ها هم‌سطح میانهٔ سینه باشند." },
  { name: "فلای دمبل", englishName: "Dumbbell Chest Fly", muscle: "سینه", equipment: "دمبل و نیمکت", instructions: "آرنج‌ها کمی خم باشند؛ دست‌ها را در قوس کنترل‌شده باز و جمع کن." },
  { name: "قفسه سیم‌کش از بالا", englishName: "High Cable Crossover", muscle: "سینه", equipment: "سیم‌کش", instructions: "با تنهٔ ثابت دستگیره‌ها را به سمت پایین و جلوی بدن جمع کن." },
  { name: "قفسه سیم‌کش از پایین", englishName: "Low Cable Fly", muscle: "سینه", equipment: "سیم‌کش", instructions: "دستگیره‌ها را از پایین به سمت جلوی بالای سینه بیاور و شانه را بالا ننداز." },
  { name: "قفسه دستگاه", englishName: "Pec Deck Fly", muscle: "سینه", equipment: "دستگاه پک‌دک", instructions: "پشت را به پشتی تکیه بده و حرکت را با دامنهٔ بدون درد انجام بده." },
  { name: "شنا سوئدی", englishName: "Push-Up", muscle: "سینه", equipment: "وزن بدن", instructions: "بدن را یک‌خط نگه دار و سینه را بین دست‌ها به‌آرامی پایین ببر." },
  { name: "شنا روی زانو", englishName: "Kneeling Push-Up", muscle: "سینه", equipment: "وزن بدن", instructions: "از زانوها تکیه‌گاه بگیر و تنه را صاف نگه دار؛ دامنه را کنترل کن." },
  { name: "شنا دست جمع", englishName: "Close-Grip Push-Up", muscle: "سینه و پشت بازو", equipment: "وزن بدن", instructions: "دست‌ها را نزدیک‌تر قرار بده و آرنج‌ها را در مسیر طبیعی حرکت نگه دار." },
  { name: "دیپ سینه", englishName: "Chest Dip", muscle: "سینه", equipment: "پارالل", instructions: "تنه را کمی به جلو متمایل کن و فقط تا دامنهٔ راحت پایین برو." },
  { name: "پرس سینه اسمیت", englishName: "Smith Machine Bench Press", muscle: "سینه", equipment: "دستگاه اسمیت و نیمکت", instructions: "نیمکت را زیر مسیر میله تنظیم کن و حرکت را بدون قفل‌کردن شدید آرنج تمام کن." },
  { name: "پول‌اور دمبل", englishName: "Dumbbell Pullover", muscle: "سینه و زیربغل", equipment: "دمبل و نیمکت", instructions: "آرنج‌ها کمی خم؛ دمبل را فقط تا جایی پشت سر ببر که شانه بدون درد بماند." },

  // پشت و زیربغل
  { name: "بارفیکس دست باز", englishName: "Wide-Grip Pull-Up", muscle: "زیربغل", equipment: "میله بارفیکس", instructions: "از آویزان فعال شروع کن و آرنج‌ها را به سمت پایین بکش." },
  { name: "بارفیکس دست برعکس", englishName: "Chin-Up", muscle: "زیربغل و جلو بازو", equipment: "میله بارفیکس", instructions: "کف دست رو به خودت؛ بدون تاب‌دادن بدن چانه را از میله عبور بده." },
  { name: "لت سیم‌کش دست باز", englishName: "Wide-Grip Lat Pulldown", muscle: "زیربغل", equipment: "دستگاه سیم‌کش", instructions: "میله را جلوی بدن به سمت بالای سینه بکش؛ پشت را بیش از حد عقب نبر." },
  { name: "لت سیم‌کش دست جمع", englishName: "Close-Grip Lat Pulldown", muscle: "زیربغل", equipment: "دستگاه سیم‌کش", instructions: "دستگیره را به سمت بالای سینه پایین بیاور و برگشت را آهسته کنترل کن." },
  { name: "لت سیم‌کش دست خنثی", englishName: "Neutral-Grip Lat Pulldown", muscle: "زیربغل", equipment: "دستگاه سیم‌کش", instructions: "دستگیرهٔ خنثی را با آرنج‌های نزدیک بدن به سمت سینه بکش." },
  { name: "زیربغل هالتر خم", englishName: "Bent-Over Barbell Row", muscle: "پشت میانی و زیربغل", equipment: "هالتر", instructions: "ستون فقرات خنثی و زانو کمی خم؛ هالتر را به سمت پایین شکم بکش." },
  { name: "پارویی پندلی", englishName: "Pendlay Row", muscle: "پشت میانی", equipment: "هالتر", instructions: "در هر تکرار هالتر را از زمین شروع کن و تنه را نزدیک حالت افقی نگه دار." },
  { name: "زیربغل دمبل تک‌دست", englishName: "Single-Arm Dumbbell Row", muscle: "زیربغل", equipment: "دمبل و نیمکت", instructions: "تنه را ثابت نگه دار و دمبل را به سمت لگن بکش، نه به سمت شانه." },
  { name: "پارویی دمبل روی نیمکت شیب‌دار", englishName: "Chest-Supported Dumbbell Row", muscle: "پشت میانی", equipment: "دمبل و نیمکت شیب‌دار", instructions: "سینه را به نیمکت تکیه بده و آرنج‌ها را با کنترل به عقب بکش." },
  { name: "قایقی سیم‌کش", englishName: "Seated Cable Row", muscle: "پشت میانی", equipment: "دستگاه سیم‌کش", instructions: "تنه را ثابت نگه دار، دستگیره را به سمت شکم بکش و کتف‌ها را جمع کن." },
  { name: "تی‌بار رو", englishName: "T-Bar Row", muscle: "پشت میانی و زیربغل", equipment: "دستگاه تی‌بار یا هالتر", instructions: "کمر را خنثی نگه دار و دستگیره را به سمت پایین سینه یا شکم بکش." },
  { name: "پارویی دستگاه سینه‌تکیه", englishName: "Machine Chest-Supported Row", muscle: "پشت میانی", equipment: "دستگاه پارویی", instructions: "سینه را به پد تکیه بده و وزنه را بدون تکان‌دادن تنه بکش." },
  { name: "پول‌اور سیم‌کش دست صاف", englishName: "Straight-Arm Cable Pulldown", muscle: "زیربغل", equipment: "سیم‌کش", instructions: "آرنج را تقریباً ثابت نگه دار و دستگیره را با عضلات زیربغل تا ران پایین بکش." },
  { name: "ددلیفت کلاسیک", englishName: "Conventional Deadlift", muscle: "زنجیره خلفی و پشت", equipment: "هالتر", instructions: "هالتر نزدیک ساق، ستون فقرات خنثی و فشار از پاها؛ وزنه را فقط با فرم مناسب بلند کن." },
  { name: "بک اکستنشن", englishName: "Back Extension", muscle: "پشت پایین و باسن", equipment: "دستگاه بک اکستنشن", instructions: "از مفصل لگن خم شو و تا خط بدن بالا بیا؛ کمر را بیش از حد گود نکن." },

  // سرشانه و عضلات کتف
  { name: "پرس سرشانه هالتر ایستاده", englishName: "Standing Barbell Overhead Press", muscle: "سرشانه", equipment: "هالتر", instructions: "باسن و شکم را منقبض نگه دار و هالتر را در مسیر نزدیک صورت بالا ببر." },
  { name: "پرس سرشانه دمبل نشسته", englishName: "Seated Dumbbell Shoulder Press", muscle: "سرشانه", equipment: "دمبل و نیمکت", instructions: "پشت را به پشتی تکیه بده و دمبل‌ها را تا دامنهٔ راحت پایین بیاور." },
  { name: "آرنولد پرس", englishName: "Arnold Press", muscle: "سرشانه", equipment: "دمبل", instructions: "چرخش ساعد را آرام و بدون درد انجام بده؛ کمر را بیش از حد قوس نده." },
  { name: "نشر جانب دمبل", englishName: "Dumbbell Lateral Raise", muscle: "سرشانه میانی", equipment: "دمبل", instructions: "آرنج کمی خم و وزنه سبک؛ دست‌ها را تا حدود ارتفاع شانه بالا بیاور." },
  { name: "نشر جانب سیم‌کش تک‌دست", englishName: "Single-Arm Cable Lateral Raise", muscle: "سرشانه میانی", equipment: "سیم‌کش", instructions: "با کشش یکنواخت دست را از کنار بدن تا ارتفاع شانه بالا بیاور." },
  { name: "نشر جانب دستگاه", englishName: "Machine Lateral Raise", muscle: "سرشانه میانی", equipment: "دستگاه نشر جانب", instructions: "پد را روی بازو تنظیم کن و تکرارها را بدون پرتاب وزنه انجام بده." },
  { name: "نشر جلو دمبل", englishName: "Dumbbell Front Raise", muscle: "سرشانه جلویی", equipment: "دمبل", instructions: "دست را تا ارتفاع شانه بالا بیاور و تنه را ثابت نگه دار." },
  { name: "نشر جلو صفحه", englishName: "Plate Front Raise", muscle: "سرشانه جلویی", equipment: "صفحه وزنه", instructions: "صفحه را با آرنج کمی خم تا ارتفاع شانه بالا بیاور." },
  { name: "فلای معکوس دمبل", englishName: "Dumbbell Reverse Fly", muscle: "سرشانه پشتی", equipment: "دمبل", instructions: "از لگن خم شو و دست‌ها را با آرنج نرم به طرفین باز کن." },
  { name: "فلای معکوس دستگاه", englishName: "Reverse Pec Deck", muscle: "سرشانه پشتی", equipment: "دستگاه پک‌دک", instructions: "دستگیره‌ها را با کنترل به عقب ببر و شانه‌ها را بالا نینداز." },
  { name: "فیس‌پول سیم‌کش", englishName: "Cable Face Pull", muscle: "سرشانه پشتی و کتف", equipment: "سیم‌کش و طناب", instructions: "طناب را به سمت صورت بکش و در پایان دست‌ها را از هم باز کن." },
  { name: "لندماین پرس تک‌دست", englishName: "Single-Arm Landmine Press", muscle: "سرشانه", equipment: "هالتر و پایه لندماین", instructions: "وزنه را در مسیر مورب بالا ببر و تنه را بدون چرخش نگه دار." },
  { name: "چرخش خارجی شانه با کش", englishName: "Band External Rotation", muscle: "روتاتور کاف", equipment: "کش مقاومتی", instructions: "آرنج را کنار پهلو ثابت کن و ساعد را در دامنهٔ کنترل‌شده به بیرون بچرخان." },
  { name: "شراگ دمبل", englishName: "Dumbbell Shrug", muscle: "کول", equipment: "دمبل", instructions: "شانه‌ها را مستقیم به سمت بالا ببر و از چرخاندن آن‌ها خودداری کن." },

  // جلو بازو و ساعد
  { name: "جلو بازو هالتر ایستاده", englishName: "Standing Barbell Curl", muscle: "جلو بازو", equipment: "هالتر", instructions: "آرنج‌ها را نزدیک بدن نگه دار و بدون تاب تنه وزنه را بالا ببر." },
  { name: "جلو بازو EZ", englishName: "EZ-Bar Curl", muscle: "جلو بازو", equipment: "هالتر EZ", instructions: "مچ را در وضعیت راحت نگه دار و بخش پایین‌رفتن را کنترل کن." },
  { name: "جلو بازو دمبل تناوبی", englishName: "Alternating Dumbbell Curl", muscle: "جلو بازو", equipment: "دمبل", instructions: "هر دست را جداگانه بالا بیاور و تنه را ثابت نگه دار." },
  { name: "جلو بازو دمبل روی میز شیب‌دار", englishName: "Incline Dumbbell Curl", muscle: "جلو بازو", equipment: "دمبل و نیمکت شیب‌دار", instructions: "بازوها را عقب‌تر از تنه نگه دار و از کشش بدون درد استفاده کن." },
  { name: "هامر کرل", englishName: "Dumbbell Hammer Curl", muscle: "جلو بازو و براکیالیس", equipment: "دمبل", instructions: "کف دست‌ها روبه‌روی هم بمانند و آرنج‌ها کنار بدن ثابت باشند." },
  { name: "هامر کرل ضربدری", englishName: "Cross-Body Hammer Curl", muscle: "جلو بازو و ساعد", equipment: "دمبل", instructions: "دمبل را به سمت شانهٔ مخالف بالا بیاور بدون اینکه تنه بچرخد." },
  { name: "جلو بازو لاری", englishName: "Preacher Curl", muscle: "جلو بازو", equipment: "میز لاری و هالتر EZ", instructions: "بازو را روی پد ثابت کن و آرنج را در پایین حرکت قفل نکن." },
  { name: "جلو بازو سیم‌کش", englishName: "Cable Biceps Curl", muscle: "جلو بازو", equipment: "سیم‌کش", instructions: "کشش کابل را حفظ کن و از حرکت‌دادن شانه‌ها پرهیز کن." },
  { name: "جلو بازو تمرکزی", englishName: "Concentration Curl", muscle: "جلو بازو", equipment: "دمبل", instructions: "آرنج را به داخل ران تکیه بده و تکرار را آهسته اجرا کن." },
  { name: "مچ‌کِرل", englishName: "Wrist Curl", muscle: "ساعد", equipment: "دمبل یا هالتر", instructions: "ساعد را روی ران یا نیمکت تکیه بده و فقط مچ را حرکت بده." },

  // پشت بازو
  { name: "پشت بازو سیم‌کش طناب", englishName: "Rope Triceps Pushdown", muscle: "پشت بازو", equipment: "سیم‌کش و طناب", instructions: "آرنج‌ها کنار پهلو ثابت بمانند و طناب را در پایین کمی از هم باز کن." },
  { name: "پشت بازو سیم‌کش میله صاف", englishName: "Straight-Bar Triceps Pushdown", muscle: "پشت بازو", equipment: "سیم‌کش", instructions: "فقط ساعد را پایین ببر و شانه‌ها را ثابت نگه دار." },
  { name: "پشت بازو سیم‌کش بالای سر", englishName: "Overhead Cable Triceps Extension", muscle: "پشت بازو", equipment: "سیم‌کش و طناب", instructions: "آرنج‌ها رو به جلو باشند و ساعدها را بدون بازشدن بیش از حد شانه حرکت بده." },
  { name: "اسکال‌کراشر هالتر EZ", englishName: "EZ-Bar Skull Crusher", muscle: "پشت بازو", equipment: "هالتر EZ و نیمکت", instructions: "بازوها را تقریباً عمودی نگه دار و وزنه را کنترل‌شده کنار پیشانی پایین بیاور." },
  { name: "پشت بازو دمبل بالای سر", englishName: "Overhead Dumbbell Triceps Extension", muscle: "پشت بازو", equipment: "دمبل", instructions: "آرنج‌ها رو به جلو باشند؛ وزنه را فقط در دامنهٔ بدون درد پایین ببر." },
  { name: "پشت بازو کیک‌بک دمبل", englishName: "Dumbbell Triceps Kickback", muscle: "پشت بازو", equipment: "دمبل", instructions: "بازو را موازی تنه ثابت کن و ساعد را تا صاف‌شدن آرنج عقب ببر." },
  { name: "دیپ پشت بازو", englishName: "Triceps Dip", muscle: "پشت بازو", equipment: "پارالل", instructions: "تنه را نسبتاً عمودی نگه دار و با کنترل تا دامنهٔ راحت پایین برو." },
  { name: "پرس سینه دست جمع", englishName: "Close-Grip Bench Press", muscle: "پشت بازو و سینه", equipment: "هالتر و نیمکت", instructions: "دست‌ها را کمی نزدیک‌تر از عرض شانه بگیر و آرنج‌ها را در مسیر طبیعی نگه دار." },
  { name: "پشت بازو سیم‌کش تک‌دست", englishName: "Single-Arm Cable Triceps Extension", muscle: "پشت بازو", equipment: "سیم‌کش", instructions: "آرنج را ثابت نگه دار و حرکت هر دست را با کنترل کامل انجام بده." },

  // پا و چهارسر
  { name: "اسکات هالتر پشت", englishName: "Barbell Back Squat", muscle: "چهارسر و باسن", equipment: "هالتر و رک اسکات", instructions: "با دامنهٔ متناسب با تحرکت پایین برو؛ زانوها هم‌جهت پنجه‌ها باشند." },
  { name: "فرانت اسکات", englishName: "Front Squat", muscle: "چهارسر", equipment: "هالتر و رک اسکات", instructions: "آرنج‌ها را بالا نگه دار و تنه را تا حد امکان عمودی حفظ کن." },
  { name: "گابلت اسکات", englishName: "Goblet Squat", muscle: "چهارسر و باسن", equipment: "دمبل یا کتل‌بل", instructions: "وزنه را جلوی سینه نگه دار و زانوها را هم‌جهت پنجه‌ها حرکت بده." },
  { name: "اسکات باکس", englishName: "Box Squat", muscle: "چهارسر و باسن", equipment: "هالتر و باکس", instructions: "به‌آرامی باکس را لمس کن، روی آن رها نشو و با فشار پاها بلند شو." },
  { name: "هاک اسکات دستگاه", englishName: "Hack Squat", muscle: "چهارسر", equipment: "دستگاه هاک اسکات", instructions: "کمر را به پشتی تکیه بده و زانوها را در مسیر پنجه‌ها نگه دار." },
  { name: "پرس پا", englishName: "Leg Press", muscle: "چهارسر و باسن", equipment: "دستگاه پرس پا", instructions: "کمر و لگن را به پشتی نگه دار و زانوها را در بالا قفل نکن." },
  { name: "اسپلیت اسکات بلغاری", englishName: "Bulgarian Split Squat", muscle: "چهارسر و باسن", equipment: "دمبل یا وزن بدن و نیمکت", instructions: "تعادل را حفظ کن و زانوی جلو را در راستای پنجه نگه دار." },
  { name: "لانج راه‌رفتنی", englishName: "Walking Lunge", muscle: "چهارسر و باسن", equipment: "دمبل یا وزن بدن", instructions: "قدم کنترل‌شده بردار و تنه را صاف نگه دار." },
  { name: "لانج معکوس", englishName: "Reverse Lunge", muscle: "چهارسر و باسن", equipment: "دمبل یا وزن بدن", instructions: "یک قدم به عقب برو و وزن را میان هر دو پا متعادل نگه دار." },
  { name: "استپ‌آپ", englishName: "Dumbbell Step-Up", muscle: "چهارسر و باسن", equipment: "باکس و دمبل", instructions: "با پای روی باکس بالا بیا و از پرتاب‌شدن با پای عقب جلوگیری کن." },
  { name: "جلو پا دستگاه", englishName: "Leg Extension", muscle: "چهارسر", equipment: "دستگاه جلو پا", instructions: "محور دستگاه را با زانو هم‌راستا کن و حرکت را بدون ضربه انجام بده." },
  { name: "اسکات سیسی کمکی", englishName: "Assisted Sissy Squat", muscle: "چهارسر", equipment: "دستگاه یا تکیه‌گاه", instructions: "با تکیه‌گاه و دامنهٔ کنترل‌شده اجرا کن؛ در صورت درد زانو متوقف شو." },
  { name: "اسکات وزن بدن", englishName: "Bodyweight Squat", muscle: "چهارسر و باسن", equipment: "وزن بدن", instructions: "پاها را به عرض راحت باز کن و زانوها را هم‌جهت پنجه‌ها نگه دار." },
  { name: "اسکات اسمیت", englishName: "Smith Machine Squat", muscle: "چهارسر و باسن", equipment: "دستگاه اسمیت", instructions: "جای پا را طوری تنظیم کن که مسیر زانو و پنجه طبیعی و راحت باشد." },

  // همسترینگ، باسن و زنجیره خلفی
  { name: "ددلیفت رومانیایی", englishName: "Romanian Deadlift", muscle: "همسترینگ و باسن", equipment: "هالتر یا دمبل", instructions: "لگن را عقب بده، زانو کمی خم و وزنه نزدیک پا حرکت کند." },
  { name: "ددلیفت پا صاف", englishName: "Stiff-Leg Deadlift", muscle: "همسترینگ", equipment: "هالتر", instructions: "دامنه را تا جایی انجام بده که ستون فقرات خنثی بماند و کشش قابل‌کنترل باشد." },
  { name: "پشت پا خوابیده", englishName: "Lying Leg Curl", muscle: "همسترینگ", equipment: "دستگاه پشت پا خوابیده", instructions: "لگن را روی پد ثابت نگه دار و پاشنه را به سمت باسن جمع کن." },
  { name: "پشت پا نشسته", englishName: "Seated Leg Curl", muscle: "همسترینگ", equipment: "دستگاه پشت پا نشسته", instructions: "پدها را درست تنظیم کن و خم‌کردن زانو را آرام اجرا کن." },
  { name: "پشت پا تک‌پا", englishName: "Single-Leg Leg Curl", muscle: "همسترینگ", equipment: "دستگاه پشت پا", instructions: "هر پا را جداگانه با دامنه و سرعت یکنواخت تمرین بده." },
  { name: "گود مورنینگ", englishName: "Good Morning", muscle: "همسترینگ و پشت پایین", equipment: "هالتر", instructions: "با وزنهٔ سبک و تسلط بر هیپ‌هینج اجرا کن؛ کمر خنثی بماند." },
  { name: "هیپ تراست هالتر", englishName: "Barbell Hip Thrust", muscle: "باسن", equipment: "هالتر و نیمکت", instructions: "در بالای حرکت لگن را کامل باز کن، بدون اینکه کمر را بیش از حد گود کنی." },
  { name: "پل باسن", englishName: "Glute Bridge", muscle: "باسن", equipment: "وزن بدن یا صفحه", instructions: "کف پاها را روی زمین بگذار و با فشار باسن لگن را بالا بیاور." },
  { name: "پول‌ترو سیم‌کش", englishName: "Cable Pull-Through", muscle: "باسن و همسترینگ", equipment: "سیم‌کش و طناب", instructions: "لگن را عقب بده و با انقباض باسن به حالت ایستاده برگرد." },
  { name: "کیک‌بک باسن سیم‌کش", englishName: "Cable Glute Kickback", muscle: "باسن", equipment: "سیم‌کش و بند مچ", instructions: "تنه را ثابت نگه دار و پا را بدون چرخش لگن به عقب ببر." },
  { name: "ابداکتور دستگاه", englishName: "Hip Abduction Machine", muscle: "سرینی میانی", equipment: "دستگاه ابداکتور", instructions: "پاها را با کنترل باز کن و از ضربه‌زدن به وزنه پرهیز کن." },
  { name: "اداکتور دستگاه", englishName: "Hip Adduction Machine", muscle: "داخل ران", equipment: "دستگاه اداکتور", instructions: "پاها را آرام به هم نزدیک کن و دامنه را بدون کشش دردناک نگه دار." },
  { name: "فراگ پامپ", englishName: "Frog Pump", muscle: "باسن", equipment: "وزن بدن", instructions: "کف پاها را به هم بچسبان و لگن را با انقباض باسن بالا بیاور." },
  { name: "کلم‌شل با کش", englishName: "Banded Clamshell", muscle: "سرینی میانی", equipment: "کش مقاومتی", instructions: "لگن را روی هم نگه دار و زانوی بالا را بدون چرخش تنه باز کن." },
  { name: "بک اکستنشن با تأکید باسن", englishName: "Glute-Focused Back Extension", muscle: "باسن و همسترینگ", equipment: "دستگاه بک اکستنشن", instructions: "حرکت را از لگن انجام بده و در بالای حرکت فقط تا خط بدن بالا بیا." },

  // ساق و جلوی ساق
  { name: "ساق پا ایستاده", englishName: "Standing Calf Raise", muscle: "ساق", equipment: "دستگاه ساق ایستاده", instructions: "پاشنه را در پایین کنترل کن و روی پنجه تا دامنهٔ کامل بالا بیا." },
  { name: "ساق پا نشسته", englishName: "Seated Calf Raise", muscle: "ساق", equipment: "دستگاه ساق نشسته", instructions: "مکث کوتاهی در کشش پایین و انقباض بالای حرکت داشته باش." },
  { name: "ساق پا پرس", englishName: "Leg Press Calf Raise", muscle: "ساق", equipment: "دستگاه پرس پا", instructions: "زانوی تقریباً صاف اما قفل‌نشده؛ فقط مچ پا را حرکت بده." },
  { name: "تیبیالیس رِیز", englishName: "Tibialis Raise", muscle: "جلوی ساق", equipment: "وزن بدن یا دستگاه", instructions: "پنجه‌ها را به سمت ساق بالا بکش و پایین‌رفتن را آهسته کنترل کن." },

  // میان‌تنه
  { name: "پلانک", englishName: "Forearm Plank", muscle: "میان‌تنه", equipment: "وزن بدن", instructions: "سر، لگن و پاشنه را در یک خط نگه دار و شکم را منقبض کن." },
  { name: "پلانک بغل", englishName: "Side Plank", muscle: "مورب شکمی", equipment: "وزن بدن", instructions: "لگن را بالا نگه دار و بدن را از سر تا پا در یک خط حفظ کن." },
  { name: "کرانچ", englishName: "Crunch", muscle: "شکم", equipment: "وزن بدن", instructions: "با جمع‌کردن دنده‌ها به سمت لگن بالا بیا؛ گردن را نکش." },
  { name: "کرانچ سیم‌کش", englishName: "Cable Crunch", muscle: "شکم", equipment: "سیم‌کش و طناب", instructions: "لگن را ثابت نگه دار و تنه را با انقباض شکم خم کن." },
  { name: "کرانچ معکوس", englishName: "Reverse Crunch", muscle: "شکم پایینی", equipment: "وزن بدن", instructions: "با جمع‌کردن لگن زانوها را به سمت سینه بیاور؛ تاب نده." },
  { name: "بالا آوردن زانو از میله", englishName: "Hanging Knee Raise", muscle: "شکم", equipment: "میله بارفیکس", instructions: "از تاب‌خوردن جلوگیری کن و زانوها را با کنترل بالا بیاور." },
  { name: "بالا آوردن پا از میله", englishName: "Hanging Leg Raise", muscle: "شکم", equipment: "میله بارفیکس", instructions: "با کنترل و دامنهٔ قابل‌حفظ اجرا کن؛ از تاب‌دادن بدن پرهیز کن." },
  { name: "رول‌اوت چرخ شکم", englishName: "Ab Wheel Rollout", muscle: "میان‌تنه", equipment: "چرخ شکم", instructions: "شکم را محکم نگه دار و فقط تا دامنه‌ای جلو برو که کمر گود نشود." },
  { name: "روشن توئیست", englishName: "Russian Twist", muscle: "مورب شکمی", equipment: "وزن بدن یا توپ", instructions: "تنه را کنترل‌شده بچرخان؛ حرکت از کمر و تنه باشد نه پرتاب دست‌ها." },
  { name: "پالوف پرس", englishName: "Pallof Press", muscle: "ضدچرخش میان‌تنه", equipment: "سیم‌کش یا کش مقاومتی", instructions: "دستگیره را جلو ببر و در برابر چرخش تنه مقاومت کن." },
  { name: "ددباگ", englishName: "Dead Bug", muscle: "میان‌تنه", equipment: "وزن بدن", instructions: "کمر را آرام به زمین نزدیک نگه دار و دست و پای مخالف را دراز کن." },
  { name: "برد داگ", englishName: "Bird Dog", muscle: "میان‌تنه و پشت", equipment: "وزن بدن", instructions: "دست و پای مخالف را دراز کن بدون اینکه لگن بچرخد یا کمر گود شود." },
  { name: "بایسیکل کرانچ", englishName: "Bicycle Crunch", muscle: "شکم و مورب", equipment: "وزن بدن", instructions: "آرنج را به سمت زانوی مخالف نزدیک کن و حرکت را آهسته نگه دار." },
  { name: "چاپ سیم‌کش", englishName: "Cable Wood Chop", muscle: "مورب شکمی", equipment: "سیم‌کش", instructions: "چرخش را از تنه و لگن کنترل کن و از کشیدن ناگهانی دست‌ها پرهیز کن." },

  // هوازی و حرکات عملکردی
  { name: "پیاده‌روی یا دویدن روی تردمیل", englishName: "Treadmill Walk or Run", muscle: "هوازی", equipment: "تردمیل", instructions: "سرعت و شیب را متناسب با سطح آمادگی تنظیم کن و از دسته‌ها آویزان نشو." },
  { name: "دوچرخه ثابت", englishName: "Stationary Bike", muscle: "هوازی و پا", equipment: "دوچرخه ثابت", instructions: "ارتفاع صندلی را طوری تنظیم کن که زانو در پایین رکاب کمی خم باشد." },
  { name: "الپتیکال", englishName: "Elliptical Trainer", muscle: "هوازی", equipment: "دستگاه الپتیکال", instructions: "تنه را صاف نگه دار و فشار را یکنواخت بین پاها تقسیم کن." },
  { name: "دستگاه پارویی", englishName: "Indoor Rowing Machine", muscle: "هوازی و کل بدن", equipment: "دستگاه روئینگ", instructions: "ترتیب حرکت: فشار پاها، بازشدن تنه، سپس کشیدن دست‌ها؛ برگشت برعکس." },
  { name: "طناب‌زدن", englishName: "Jump Rope", muscle: "هوازی و ساق", equipment: "طناب", instructions: "پرش کوتاه از مچ پا انجام بده و طناب را با چرخش مچ بچرخان." },
  { name: "استپ‌میل", englishName: "Stair Climber", muscle: "هوازی و پا", equipment: "دستگاه پله‌نورد", instructions: "گام‌ها را ریتمیک بردار و وزن بدن را روی دسته‌ها نینداز." },
  { name: "ایربایک", englishName: "Air Bike", muscle: "هوازی و کل بدن", equipment: "ایربایک", instructions: "شدت را تدریجی بالا ببر و تنه را کنترل‌شده نگه دار." },
  { name: "مانتین کلایمر", englishName: "Mountain Climber", muscle: "هوازی و میان‌تنه", equipment: "وزن بدن", instructions: "در وضعیت شنا بمان و زانوها را متناوب بدون افت لگن جلو بیاور." },
  { name: "برپی", englishName: "Burpee", muscle: "هوازی و کل بدن", equipment: "وزن بدن", instructions: "نسخهٔ ساده‌تر را بدون پرش اجرا کن و کیفیت فرود را بر سرعت مقدم بدان." },
  { name: "جامپینگ جک", englishName: "Jumping Jack", muscle: "هوازی", equipment: "وزن بدن", instructions: "با فرود نرم و ریتم یکنواخت دست و پا را باز و بسته کن." },
  { name: "باکس جامپ", englishName: "Box Jump", muscle: "توان و پا", equipment: "باکس", instructions: "ارتفاع امن انتخاب کن، روی باکس نرم فرود بیا و برای پایین‌آمدن قدم بردار." },

  // کشش و تحرک‌پذیری
  { name: "کشش فلکسور لگن", englishName: "Half-Kneeling Hip Flexor Stretch", muscle: "تحرک‌پذیری لگن", equipment: "وزن بدن", instructions: "لگن را کمی به جلو بچرخان و کشش ملایم جلوی ران را حفظ کن." },
  { name: "کشش همسترینگ", englishName: "Hamstring Stretch", muscle: "تحرک‌پذیری پشت ران", equipment: "وزن بدن یا بند کششی", instructions: "از مفصل لگن خم شو و کشش ملایم را بدون گردکردن اجباری کمر نگه دار." },
  { name: "کشش چهارسر ایستاده", englishName: "Standing Quadriceps Stretch", muscle: "تحرک‌پذیری چهارسر", equipment: "وزن بدن", instructions: "زانوها را کنار هم نگه دار و لگن را خنثی حفظ کن." },
  { name: "کشش ساق کنار دیوار", englishName: "Wall Calf Stretch", muscle: "تحرک‌پذیری ساق", equipment: "دیوار", instructions: "پاشنه را روی زمین نگه دار و بدن را آرام به سمت دیوار ببر." },
  { name: "کشش سینه کنار در", englishName: "Doorway Chest Stretch", muscle: "تحرک‌پذیری سینه و شانه", equipment: "چارچوب در", instructions: "ساعد را روی چارچوب بگذار و تنه را آرام از آن دور کن." },
  { name: "کت‌کاو", englishName: "Cat-Cow Stretch", muscle: "تحرک‌پذیری ستون فقرات", equipment: "وزن بدن", instructions: "ستون فقرات را آرام گرد و سپس باز کن؛ حرکت را با تنفس هماهنگ کن." },
  { name: "چرخش کتاب باز", englishName: "Open Book Thoracic Rotation", muscle: "تحرک‌پذیری ستون فقرات سینه‌ای", equipment: "وزن بدن", instructions: "زانوها را روی هم نگه دار و دست بالایی را با چرخش آرام باز کن." },
  { name: "ورلدز گریتست استرچ", englishName: "World's Greatest Stretch", muscle: "تحرک‌پذیری کل بدن", equipment: "وزن بدن", instructions: "لانج عمیق کنترل‌شده انجام بده و چرخش تنه را بدون فشار اضافه اجرا کن." },
  { name: "موبیلیتی مچ پا کنار دیوار", englishName: "Knee-to-Wall Ankle Mobility", muscle: "تحرک‌پذیری مچ پا", equipment: "دیوار", instructions: "زانو را در امتداد پنجه به سمت دیوار ببر، در حالی که پاشنه روی زمین است." },
  { name: "دیپ اسکوات نگه‌دار", englishName: "Deep Squat Hold", muscle: "تحرک‌پذیری لگن و مچ پا", equipment: "وزن بدن", instructions: "در دامنهٔ راحت بنشین و با تنفس آرام، زانوها را در راستای پنجه‌ها نگه دار." },
  { name: "اسلاید دیواری شانه", englishName: "Wall Slide", muscle: "تحرک‌پذیری شانه", equipment: "دیوار", instructions: "پشت و ساعد را تا حد راحت به دیوار نزدیک نگه دار و دست‌ها را بالا و پایین ببر." },
  { name: "پاس‌ترو شانه با کش", englishName: "Band Shoulder Pass-Through", muscle: "تحرک‌پذیری شانه", equipment: "کش مقاومتی", instructions: "فاصلهٔ دست‌ها را زیاد بگیر و کش را آرام از جلوی بدن به پشت سر ببر." },
  { name: "پرس آپ اسکاپولا", englishName: "Scapular Push-Up", muscle: "کنترل کتف", equipment: "وزن بدن", instructions: "آرنج‌ها صاف بمانند و فقط کتف‌ها را جمع و از هم دور کن." },
  { name: "چرخش خارجی شانه با کش سبک", englishName: "Light Band Shoulder External Rotation", muscle: "تحرک‌پذیری شانه", equipment: "کش مقاومتی", instructions: "مقاومت کم انتخاب کن و حرکت را آرام، بدون درد و با آرنج ثابت انجام بده." },
];

