"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, FileText, LayoutDashboard, MessageSquare, ScrollText } from "lucide-react";

import { cn } from "@/lib/utils";

const navigation = [
  { href: "/documents", label: "Documents", icon: FileText },
  { href: "/chat", label: "Study Chat", icon: MessageSquare },
  { href: "/quizzes", label: "Quizzes", icon: ScrollText },
  { href: "/progress", label: "Progress", icon: BarChart3 }
];

export function AppSidebar() {
  const pathname = usePathname();

  return (
    <aside className="hidden w-72 shrink-0 border-r border-border/70 bg-white/80 p-6 backdrop-blur xl:block">
      <div className="mb-10 flex items-center gap-3">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary text-primary-foreground">
          <LayoutDashboard className="h-5 w-5" />
        </div>
        <div>
          <p className="font-display text-lg font-semibold">AI Study Assistant</p>
          <p className="text-sm text-muted-foreground">Focused learning workspace</p>
        </div>
      </div>

      <nav className="space-y-2">
        {navigation.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href || pathname.startsWith(`${item.href}/`);

          return (
            <Link
              key={item.href}
              href={item.href as any}
              className={cn(
                "flex items-center gap-3 rounded-2xl px-4 py-3 text-sm font-medium transition-colors",
                active
                  ? "bg-primary text-primary-foreground shadow-sm"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              )}
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
