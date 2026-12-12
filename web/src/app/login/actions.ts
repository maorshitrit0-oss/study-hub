"use server";

import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { supabaseServer } from "@/lib/supabase/server";
import { DB_TARGET } from "@/lib/supabase/target";

export type AuthState = { error?: string; message?: string };

export async function authenticate(_: AuthState, form: FormData): Promise<AuthState> {
  const email = String(form.get("email") || "").trim();
  const password = String(form.get("password") || "");
  const mode = form.get("mode");
  const sb = await supabaseServer();

  if (mode === "signup") {
    if (password.length < 10) return { error: "בחר סיסמה של לפחות 10 תווים" };
    const origin = (await headers()).get("origin") ?? "";
    const { data, error } = await sb.auth.signUp({
      email,
      password,
      options: { emailRedirectTo: `${origin}/auth/callback` },
    });
    if (error) return { error: translate(error.message) };
    if (!data.session) return { message: "נשלח אליך מייל אימות. לחץ על הקישור שבו ואז התחבר." };
  } else {
    // On the second project (12–22/12/2026) his account is "<name>+study@..." (the plain address is his finance app's
    // user there), so the plain address he is used to typing is signed in as the +study one.
    const login = DB_TARGET === "media" && !email.split("@")[0].includes("+") ? email.replace("@", "+study@") : email;
    const { error } = await sb.auth.signInWithPassword({ email: login, password });
    if (error) return { error: translate(error.message) };
  }
  redirect("/");
}

export async function signOut() {
  const sb = await supabaseServer();
  await sb.auth.signOut();
  redirect("/login");
}

function translate(msg: string) {
  if (/invalid login/i.test(msg)) return "אימייל או סיסמה שגויים";
  if (/already registered/i.test(msg)) return "המשתמש כבר קיים - התחבר במקום להירשם";
  if (/at least/i.test(msg)) return "הסיסמה קצרה מדי (לפחות 6 תווים)";
  if (/not confirmed/i.test(msg)) return "צריך לאשר את המייל קודם (בדוק את תיבת הדואר)";
  return msg;
}
