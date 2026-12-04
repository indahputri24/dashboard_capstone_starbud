import "server-only";
import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";

// Jika website Starbud sudah punya helper Supabase server client, pakai milik Anda dan hapus file ini.
export async function createClient() {
  const cookieStore = await cookies();
  return createServerClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!, {
    cookies: {
      getAll: () => cookieStore.getAll(),
      setAll: (list) => {
        try {
          list.forEach(({ name, value, options }) => cookieStore.set(name, value, options));
        } catch {
          // dipanggil dari Server Component: refresh cookie ditangani middleware website
        }
      },
    },
  });
}
