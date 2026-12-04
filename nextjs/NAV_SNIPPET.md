Dependensi (bila belum ada): `npm i jose @supabase/ssr @supabase/supabase-js server-only`

Menu navigasi: tampilkan hanya untuk admin supaya visitor tidak melihat tautannya (ini hanya kenyamanan; perlindungan sebenarnya
ada di `page.tsx` dan `route.ts`, yang diperiksa di server).

```tsx
{isAdmin && <Link href="/dashboard-analisis-produk">Dashboard Analisis Produk</Link>}
```
