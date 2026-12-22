"use client";

import Link from "next/link";
import { useParams, usePathname, useRouter } from "next/navigation";
import { logoutSession } from "@/lib/api";
import { clearSession, getDisplayName } from "@/lib/auth-storage";
import { MiraLogo } from "@/components/MiraLogo";
import { trainerPath } from "@/lib/routes";

export function TrainerShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const params = useParams();
  const publicId = typeof params.publicId === "string" ? params.publicId : "";
  const name = getDisplayName() ?? "Coach";

  const nav = publicId
    ? [
        { href: trainerPath(publicId), label: "Overview" },
        { href: trainerPath(publicId, "clients"), label: "Clients" },
        { href: trainerPath(publicId, "requests"), label: "Requests" },
      ]
    : [
        { href: "/trainer", label: "Overview" },
        { href: "/trainer/clients", label: "Clients" },
        { href: "/trainer/requests", label: "Requests" },
      ];

  function logout() {
    void logoutSession().finally(() => {
      clearSession();
      router.push("/");
    });
  }

  const homeHref = publicId ? trainerPath(publicId) : "/trainer";

  return (
    <div className="app-viewport-shell flex flex-col bg-[#050608] text-zinc-100">
      <header className="safe-px z-20 shrink-0 border-b border-white/10 bg-[#0a0c0f]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-2 py-3 sm:gap-4 sm:py-4">
          <Link href={homeHref} className="flex items-center gap-2 tracking-tight">
            <MiraLogo height={32} />
            <span className="text-xs font-medium uppercase tracking-wider text-zinc-500">Trainer</span>
          </Link>
          <nav className="hidden items-center gap-1 md:flex">
            {nav.map((item) => {
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`rounded-full px-4 py-2 text-sm transition ${
                    active ? "bg-lime-400/15 text-lime-300" : "text-zinc-400 hover:text-zinc-200"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <div className="flex items-center gap-3">
            <span className="hidden text-sm text-zinc-400 sm:inline">{name}</span>
            <button
              type="button"
              onClick={logout}
              className="rounded-full border border-white/10 px-3 py-1.5 text-sm text-zinc-300 hover:bg-white/5"
            >
              Sign out
            </button>
          </div>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-4 pb-3 [-ms-overflow-style:none] [scrollbar-width:none] md:hidden [&::-webkit-scrollbar]:hidden">
          {nav.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`shrink-0 rounded-full px-4 py-2 text-sm transition ${
                  active ? "bg-lime-400/15 text-lime-300" : "text-zinc-400 hover:text-zinc-200"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
      </header>
      <main className="scroll-main safe-px safe-pb mx-auto w-full max-w-7xl py-6 md:py-8">{children}</main>
    </div>
  );
}