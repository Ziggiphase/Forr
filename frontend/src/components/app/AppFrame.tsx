"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import {
  Bell, Bike, Bot, Building2, ChartColumn, ChevronDown, CircleHelp, CreditCard, Inbox,
  LayoutDashboard, LogOut, Menu, Package, Plug, Plus, Settings, ShoppingBag, User, X,
} from "lucide-react";
import { api, logout } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { businessPath, businessTabs } from "@/lib/site";
import type { Business, Notification, Overview } from "@/lib/types";
import SearchBox from "./SearchBox";

type Me = { name?: string; email?: string };

const tabIcons: Record<string, typeof Inbox> = {
  "": LayoutDashboard, inbox: Inbox, products: Package, agent: Bot, channels: Plug,
  orders: ShoppingBag, analytics: ChartColumn, billing: CreditCard, settings: Settings,
};

// /dashboard/businesses/<id>/<segment>... → { id, segment }. "new" is the Add business page, not an id.
function parseBusinessPath(pathname: string) {
  const m = pathname.match(/^\/dashboard\/businesses\/([^/]+)(?:\/([^/]+))?/);
  if (!m || m[1] === "new") return null;
  return { id: m[1], segment: m[2] ?? "" };
}

export default function AppFrame({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname() ?? "";
  const [me, setMe] = useState<Me | null>(null);
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [inboxUnread, setInboxUnread] = useState(0);
  const [loading, setLoading] = useState(true);
  const [menu, setMenu] = useState<"switcher" | "account" | "bell" | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const barRef = useRef<HTMLDivElement>(null);

  const current = parseBusinessPath(pathname);
  const currentBusiness = businesses.find((b) => b.id === current?.id);

  // Route protection happens in src/proxy.ts and on the backend; this loads the frame's data.
  useEffect(() => {
    const businessId = parseBusinessPath(pathname)?.id;
    (async () => {
      try {
        // A 401 from any of these sends the user to log in (lib/api.ts).
        const [meData, bizData, notifData] = await Promise.all([
          api<Me>("/users/me"),
          api<Business[]>("/businesses").catch(() => [] as Business[]),
          api<Notification[]>("/notifications").catch(() => [] as Notification[]),
        ]);
        setMe(meData);
        setBusinesses(bizData);
        setNotifications(notifData);
        if (businessId) {
          // Unread count for the Inbox link; a missing business simply shows none.
          api<Overview>(`/businesses/${businessId}/overview`)
            .then((o) => setInboxUnread(o.stats.unread))
            .catch(() => setInboxUnread(0));
        }
      } catch {
        // api() has already redirected on an expired session; anything else leaves the frame usable.
      } finally {
        setLoading(false);
      }
    })();
  }, [router, pathname]);

  const unread = notifications.filter((n) => !n.is_read).length;

  // The Notifications page announces reads, so the bell count drops straight away.
  useEffect(() => {
    const refresh = () => api<Notification[]>("/notifications").then(setNotifications, () => undefined);
    window.addEventListener("forr:notifications-changed", refresh);
    return () => window.removeEventListener("forr:notifications-changed", refresh);
  }, []);

  // Business settings announces a rename, so the switcher shows the new name straight away.
  useEffect(() => {
    const refresh = () => api<Business[]>("/businesses").then(setBusinesses, () => undefined);
    window.addEventListener("forr:businesses-changed", refresh);
    return () => window.removeEventListener("forr:businesses-changed", refresh);
  }, []);

  // The Inbox announces when a conversation is read, so the sidebar badge stays right without a page change.
  useEffect(() => {
    const businessId = parseBusinessPath(pathname)?.id;
    if (!businessId) return;
    const refresh = () =>
      api<Overview>(`/businesses/${businessId}/overview`).then(
        (o) => setInboxUnread(o.stats.unread),
        () => undefined,
      );
    window.addEventListener("forr:inbox-changed", refresh);
    return () => window.removeEventListener("forr:inbox-changed", refresh);
  }, [pathname]);

  // Close menus on navigation (reset during render, React's recommended pattern).
  const [lastPath, setLastPath] = useState(pathname);
  if (pathname !== lastPath) {
    setLastPath(pathname);
    setMenu(null);
    setSidebarOpen(false);
  }
  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (barRef.current && !barRef.current.contains(e.target as Node)) setMenu(null);
    };
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, []);

  const signOut = async () => {
    await logout();
    router.push("/");
    router.refresh();
  };

  if (loading) {
    return <div className="flex min-h-screen items-center justify-center text-sm text-slate">Loading…</div>;
  }

  const fullBleed = pathname.includes("/inbox");

  const navLink = (active: boolean) =>
    `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium ${active ? "bg-coral-tint text-coral-hover" : "text-ink hover:bg-mist"}`;
  // Riders belong to the account, not one business, so the link shows in both sidebars.
  const ridersActive = pathname.startsWith("/dashboard/riders");
  const businessesActive = pathname === "/dashboard" || pathname.startsWith("/dashboard/businesses");
  const ridersLink = (
    <Link href="/dashboard/riders" aria-current={ridersActive ? "page" : undefined} className={navLink(ridersActive)}>
      <Bike className="h-4 w-4" aria-hidden />
      Delivery riders
    </Link>
  );

  const sidebar = (
    <nav className="flex flex-col gap-1 p-3" aria-label="App">
      {current ? (
        <>
          <Link href="/dashboard" className="mb-2 px-3 py-1 text-xs font-medium text-slate hover:text-ink">
            ← All businesses
          </Link>
          {businessTabs.map((t) => {
            const Icon = tabIcons[t.segment];
            const active = current.segment === t.segment;
            return (
              <Link
                key={t.segment}
                href={businessPath(current.id, t.segment)}
                aria-current={active ? "page" : undefined}
                className={navLink(active)}
              >
                <Icon className="h-4 w-4" aria-hidden />
                {t.label}
                {t.segment === "inbox" && inboxUnread > 0 && (
                  <span className="ml-auto rounded-full bg-coral px-2 text-xs font-semibold leading-5 text-white" aria-label={`${inboxUnread} unread`}>
                    {inboxUnread > 99 ? "99+" : inboxUnread}
                  </span>
                )}
              </Link>
            );
          })}
          <div className="my-2 border-t border-line" aria-hidden />
          {ridersLink}
        </>
      ) : (
        <>
          <Link href="/dashboard" aria-current={businessesActive ? "page" : undefined} className={navLink(businessesActive)}>
            <Building2 className="h-4 w-4" aria-hidden />
            Businesses
          </Link>
          {ridersLink}
        </>
      )}
    </nav>
  );

  return (
    <div className="flex h-screen flex-col bg-white">
      {/* Top bar */}
      <div ref={barRef} className="flex h-14 shrink-0 items-center gap-2 border-b border-line px-3 sm:px-4">
        <button
          type="button"
          className="rounded-lg p-2 text-ink hover:bg-mist lg:hidden"
          aria-label={sidebarOpen ? "Close menu" : "Open menu"}
          onClick={() => setSidebarOpen(!sidebarOpen)}
        >
          {sidebarOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
        <Link href="/dashboard" className="hidden text-lg font-semibold tracking-tight text-ink sm:block">
          Forr
        </Link>

        {/* Business switcher */}
        <div className="relative">
          <button
            type="button"
            aria-expanded={menu === "switcher"}
            onClick={() => setMenu(menu === "switcher" ? null : "switcher")}
            className="flex max-w-[11rem] items-center gap-1 rounded-lg border border-line px-3 py-1.5 text-sm font-medium text-ink hover:bg-mist sm:max-w-xs"
          >
            <span className="truncate">{currentBusiness?.name ?? "Your businesses"}</span>
            <ChevronDown className="h-4 w-4 shrink-0" aria-hidden />
          </button>
          {menu === "switcher" && (
            <div className="absolute left-0 top-full z-50 mt-2 w-64 rounded-xl border border-line bg-white p-2 shadow-lg">
              {businesses.map((b) => (
                <Link
                  key={b.id}
                  // Keep the same tab when switching business.
                  href={businessPath(b.id, current?.segment ?? "")}
                  className="block truncate rounded-lg px-3 py-2 text-sm text-ink hover:bg-warm"
                >
                  {b.name}
                </Link>
              ))}
              <Link
                href="/dashboard/businesses/new"
                className="mt-1 flex items-center gap-2 border-t border-line px-3 pb-1 pt-3 text-sm font-medium text-coral"
              >
                <Plus className="h-4 w-4" aria-hidden /> Add business
              </Link>
            </div>
          )}
        </div>

        <div className="ml-2 hidden flex-1 md:block">
          <SearchBox />
        </div>

        <div className="ml-auto flex items-center gap-1">
          <div className="relative">
            <button
              type="button"
              onClick={() => setMenu(menu === "bell" ? null : "bell")}
              aria-expanded={menu === "bell"}
              className="relative rounded-lg p-2 text-ink hover:bg-mist"
              aria-label={`Notifications${unread ? `, ${unread} unread` : ""}`}
            >
              <Bell className="h-5 w-5" />
              {unread > 0 && (
                <span className="absolute right-1 top-1 min-w-[1rem] rounded-full bg-coral px-1 text-center text-[10px] font-semibold leading-4 text-white">
                  {unread > 99 ? "99+" : unread}
                </span>
              )}
            </button>
            {menu === "bell" && (
              <div className="absolute right-0 top-full z-50 mt-2 w-80 max-w-[calc(100vw-2rem)] rounded-xl border border-line bg-white p-2 shadow-lg">
                <p className="px-3 py-2 text-sm font-semibold text-ink">Notifications</p>
                {notifications.length === 0 ? (
                  <p className="px-3 pb-3 text-sm text-slate">You&apos;re all caught up.</p>
                ) : (
                  <ul>
                    {notifications.slice(0, 5).map((n) => (
                      <li key={n.id}>
                        <Link
                          href={n.link ?? "/dashboard/notifications"}
                          onClick={() => {
                            if (!n.is_read) {
                              setNotifications((all) => all.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)));
                              api(`/notifications/${n.id}/read`, { method: "POST" }).catch(() => undefined);
                            }
                          }}
                          className="block rounded-lg px-3 py-2 hover:bg-warm"
                        >
                          <span className={`block truncate text-sm ${n.is_read ? "text-slate" : "font-semibold text-ink"}`}>{n.title}</span>
                          <span className="block truncate text-xs text-slate">
                            {timeAgo(n.created_at)} · {n.message}
                          </span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                )}
                <Link href="/dashboard/notifications" className="mt-1 block border-t border-line px-3 pb-1 pt-3 text-sm font-medium text-coral">
                  See all notifications
                </Link>
              </div>
            )}
          </div>
          <Link href="/resources/help" className="rounded-lg p-2 text-ink hover:bg-mist" aria-label="Help">
            <CircleHelp className="h-5 w-5" />
          </Link>
          <div className="relative">
            <button
              type="button"
              aria-expanded={menu === "account"}
              aria-label="Account menu"
              onClick={() => setMenu(menu === "account" ? null : "account")}
              className="flex items-center gap-1 rounded-lg p-2 text-ink hover:bg-mist"
            >
              <User className="h-5 w-5" />
              <ChevronDown className="h-4 w-4" aria-hidden />
            </button>
            {menu === "account" && (
              <div className="absolute right-0 top-full z-50 mt-2 w-56 rounded-xl border border-line bg-white p-2 shadow-lg">
                <p className="truncate px-3 py-2 text-xs text-slate">{me?.email ?? me?.name}</p>
                <Link href="/dashboard/account" className="block rounded-lg px-3 py-2 text-sm text-ink hover:bg-warm">
                  Account
                </Link>
                <Link href="/dashboard/riders" className="block rounded-lg px-3 py-2 text-sm text-ink hover:bg-warm">
                  Delivery riders
                </Link>
                <button
                  type="button"
                  onClick={signOut}
                  className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm text-ink hover:bg-warm"
                >
                  <LogOut className="h-4 w-4" aria-hidden /> Sign out
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="flex min-h-0 flex-1">
        <aside className="hidden w-60 shrink-0 overflow-y-auto border-r border-line lg:block">{sidebar}</aside>
        {sidebarOpen && (
          <aside className="fixed inset-x-0 bottom-0 top-14 z-40 overflow-y-auto bg-white lg:hidden">{sidebar}</aside>
        )}
        <main className={`flex min-w-0 flex-1 flex-col ${fullBleed ? "overflow-hidden" : "overflow-y-auto p-4 sm:p-6"}`}>
          {children}
        </main>
      </div>
    </div>
  );
}
