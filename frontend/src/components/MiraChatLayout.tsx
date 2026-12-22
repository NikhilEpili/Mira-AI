"use client";

import Link from "next/link";
import { useParams, usePathname, useRouter } from "next/navigation";
import { logoutSession } from "@/lib/api";
import { clearSession, getDisplayName } from "@/lib/auth-storage";
import { MiraLogo } from "@/components/MiraLogo";
import { clientPath } from "@/lib/routes";

export function MiraChatLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const params = useParams();
  const publicId = typeof params.publicId === "string" ? params.publicId : "";
  const name = getDisplayName() ?? "Athlete";
  const base = publicId ? clientPath(publicId) : "/coach";

  const secondaryNav = publicId
    ? [
        { href: clientPath(publicId, "workouts"), label: "Workouts" },
        { href: clientPath(publicId, "nutrition"), label: "Nutrition" },
        { href: clientPath(publicId, "progress"), label: "Progress" },
        { href: clientPath(publicId, "onboarding"), label: "Profile" },
      ]
    : [
        { href: "/workouts", label: "Workouts" },
        { href: "/nutrition", label: "Nutrition" },
        { href: "/progress", label: "Progress" },
        { href: "/onboarding", label: "Profile" },
      ];

  const onChat = pathname === base;

  function logout() {
    void logoutSession().finally(() => {
      clearSession();
      router.push("/");
    });
  }

  return (
    <div className="app-viewport-shell flex flex-col bg-[#030508] text-zinc-100 md:flex-row">
      <aside className="safe-px z-20 flex shrink-0 flex-col border-b border-white/10 bg-[#070b12] md:h-full md:w-56 md:overflow-y-auto md:border-b-0 md:border-r md:overscroll-contain">
        <div className="flex items-center justify-between gap-2 py-3 md:flex-col md:items-stretch md:gap-4 md:py-4">
          <Link href={base} className="flex flex-col gap-1 tracking-tight">
            <MiraLogo height={34} />
          </Link>
          <button
            type="button"
            onClick={logout}
            className="rounded-lg border border-white/10 px-2 py-1 text-xs text-zinc-400 hover:bg-white/5 md:hidden"
          >
            Sign out
          </button>
        </div>
        <nav className="flex gap-1 overflow-x-auto pb-3 [-ms-overflow-style:none] [scrollbar-width:none] md:flex-col md:overflow-visible md:pb-0 [&::-webkit-scrollbar]:hidden">
          <Link
            href={base}
            className={`shrink-0 rounded-xl px-4 py-2.5 text-sm font-medium transition md:mx-1 ${
              onChat
                ? "bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30"
                : "text-zinc-400 hover:bg-white/5 hover:text-zinc-200"
            }`}
          >
            Chat with Mira
          </Link>
          {secondaryNav.map((item) => {
            const active = pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`shrink-0 rounded-xl px-4 py-2 text-sm transition md:mx-1 ${
                  active ? "bg-white/10 text-zinc-200" : "text-zinc-500 hover:bg-white/5 hover:text-zinc-300"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="mt-auto hidden border-t border-white/10 p-4 md:block">
          <p className="truncate text-sm text-zinc-400">{name}</p>
          <button
            type="button"
            onClick={logout}
            className="mt-2 text-xs text-zinc-500 hover:text-zinc-300"
          >
            Sign out
          </button>
        </div>
      </aside>
      <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">{children}</div>
    </div>
  );
}