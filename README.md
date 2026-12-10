# کینتیک‌لینک

پروژه با Next.js و PostgreSQL ساخته شده است. اتصال دیتابیس با درایور `pg` انجام می‌شود؛ بنابراین Supabase در این پروژه نقش PostgreSQL را دارد و نیازی به Supabase JS client یا API keyهای Supabase نیست.

## اجرای محلی

1. یک دیتابیس PostgreSQL بسازید و `.env.example` را به `.env` کپی کنید.
2. مقدار `DATABASE_URL` را با connection string دیتابیس خود جایگزین کنید.
3. اجرا کنید:

```bash
npm install
npm run dev
```

## استقرار آزمایشی روی Render و Supabase

1. در Supabase یک پروژه بسازید و از بخش **Connect**، connection string مربوط به **Session Pooler** را بردارید. برای Render، Session Pooler معمولاً از اتصال مستقیم مناسب‌تر است؛ URI تولیدشده در داشبورد را همان‌طور که هست استفاده کنید و مطمئن شوید SSL فعال است (`sslmode=require`).
2. در Render یک **Web Service** از ریپوی GitHub بسازید. فایل `render.yaml` تنظیمات سرویس را مشخص می‌کند:
   - Build: `npm ci && npm run build`
   - Start: `npm run start`
   - Health check: `/api/health`
3. در Environment سرویس Render مقدار `DATABASE_URL` را با connection string کامل Supabase ثبت کنید. این مقدار را در GitHub یا داخل کد قرار ندهید. `SUPABASE_URL`، `anon key` و `service_role key` برای اتصال فعلی لازم نیستند.
4. بعد از اولین بازدید از اپ، endpoint بوت‌استرپ جدول‌های موردنیاز را در دیتابیس می‌سازد. `/api/health` برای بررسی اتصال دیتابیس است.

برای اجرای Blueprint، تغییرات را در GitHub قرار دهید و هنگام ساخت Web Service فایل `render.yaml` را انتخاب کنید. سرویس رایگان برای تست مناسب است، ولی ممکن است پس از مدتی بی‌استفاده‌ماندن به خواب برود.

## هشدار امنیتی

ورود فعلی نمایشی است: رمز عبور یا Supabase Auth ندارد و endpointهای API نیز احراز هویت و مجوزدهی کامل ندارند. برای تست از اطلاعات ساختگی استفاده کنید؛ پیش از استفاده عمومی یا ذخیره اطلاعات واقعی ورزشکاران، احراز هویت واقعی و کنترل دسترسی سمت سرور را اضافه کنید.
