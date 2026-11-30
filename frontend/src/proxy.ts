import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

// Route protection (Site Blueprint, section 8). An optimistic check on the session cookies:
// the backend still checks every request, and the admin area also checks the role server-side.
//   logged out + app page   -> /login?next=<page>
//   logged in  + log in / sign up -> /dashboard

const SESSION_COOKIES = ["forr_session", "forr_refresh"];
const PROTECTED = ["/dashboard", "/onboarding", "/admin"];
const LOGGED_OUT_ONLY = ["/login", "/signup"];

export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const signedIn = SESSION_COOKIES.some((name) => request.cookies.has(name));

  if (!signedIn && PROTECTED.some((p) => pathname === p || pathname.startsWith(`${p}/`))) {
    const url = new URL("/login", request.url);
    url.searchParams.set("next", pathname + search);
    return NextResponse.redirect(url);
  }
  if (signedIn && LOGGED_OUT_ONLY.includes(pathname)) {
    const next = request.nextUrl.searchParams.get("next");
    const safe = next && next.startsWith("/") && !next.startsWith("//") ? next : "/dashboard";
    return NextResponse.redirect(new URL(safe, request.url));
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/dashboard/:path*", "/onboarding", "/admin/:path*", "/login", "/signup"],
};
