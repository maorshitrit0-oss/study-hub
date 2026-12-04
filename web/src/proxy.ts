import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";
import { SUPABASE_URL, SUPABASE_KEY } from "@/lib/supabase/target";

// Refreshes the Supabase session cookie on every request and sends signed-out visitors to /login.
export async function proxy(request: NextRequest) {
  let response = NextResponse.next({ request });
  const sb = createServerClient(SUPABASE_URL, SUPABASE_KEY, {
    cookies: {
      getAll: () => request.cookies.getAll(),
      setAll: (list) => {
        list.forEach(({ name, value }) => request.cookies.set(name, value));
        response = NextResponse.next({ request });
        list.forEach(({ name, value, options }) => response.cookies.set(name, value, options));
      },
    },
  });
  const { data } = await sb.auth.getClaims();
  const path = request.nextUrl.pathname;
  // /api/cron/* is called by the database scheduler, not a signed-in user (it can only start what is due).
  if (!data?.claims && !path.startsWith("/login") && !path.startsWith("/auth") && !path.startsWith("/api/cron")) {
    return NextResponse.redirect(new URL("/login", request.url));
  }
  // Accounts with an authenticator app must finish the second step before anything else.
  if (data?.claims && !path.startsWith("/mfa") && !path.startsWith("/auth")) {
    const { data: aal } = await sb.auth.mfa.getAuthenticatorAssuranceLevel();
    if (aal?.nextLevel === "aal2" && aal.currentLevel !== "aal2") {
      return NextResponse.redirect(new URL("/mfa", request.url));
    }
  }
  return response;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|ffmpeg/|favicon.ico|icon|apple-icon|manifest.webmanifest|sw.js|.*\\.(?:png|svg|webp|jpg)$).*)"],
};
