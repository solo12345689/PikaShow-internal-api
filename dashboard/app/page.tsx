"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { Film, Radio, Search } from "lucide-react";
import { MediaCard } from "@/components/MediaCard";
import { LiveTvRecord, mediaApi, VideoRecord, VideoSectionType } from "@/lib/api";

export default function HomePage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<VideoSectionType>("main_page");
  const [records, setRecords] = useState<VideoRecord[]>([]);
  const [liveTv, setLiveTv] = useState<LiveTvRecord[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [visibleCount, setVisibleCount] = useState(48);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    mediaApi.reportInit().catch(console.error);
    mediaApi.getFlash().catch(console.error);
  }, []);

  useEffect(() => {
    let cancelled = false;
    setVisibleCount(48);
    setLoading(true);

    if (activeTab === "live_tv") {
      mediaApi
        .getVideos("live_tv")
        .then((res) => {
          if (!cancelled) setLiveTv(res.tv || []);
        })
        .catch(console.error)
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    } else if (activeTab === "main_page") {
      mediaApi
        .getVideos("main_page")
        .then((res) => {
          if (cancelled) return;
          const featured: VideoRecord[] = (res.records || []).map((r: VideoRecord) => ({
            ...r,
            _section: "main_page" as VideoSectionType,
          }));
          setRecords(featured);

          const extraSections: VideoSectionType[] = ["bollywood", "hollywood", "series"];
          Promise.allSettled(
            extraSections.map((sec) =>
              mediaApi.getVideos(sec).then((secRes) => ({
                sec,
                items: (secRes.records || secRes.series || []) as VideoRecord[],
              }))
            )
          ).then((results) => {
            if (cancelled) return;
            const seen = new Set(featured.map((r) => String(r.so ?? r.t)));
            const combined = [...featured];
            for (const r of results) {
              if (r.status === "fulfilled") {
                for (const item of r.value.items) {
                  const key = String(item.so ?? item.t);
                  if (!seen.has(key)) {
                    seen.add(key);
                    combined.push({ ...item, _section: r.value.sec });
                  }
                }
              }
            }
            setRecords(combined);
          });
        })
        .catch(console.error)
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    } else {
      mediaApi
        .getVideos(activeTab)
        .then((res) => {
          if (!cancelled) setRecords(res.records || res.series || []);
        })
        .catch(console.error)
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }

    return () => {
      cancelled = true;
    };
  }, [activeTab]);

  // Client-side search across the currently loaded catalog (matching PikaShow behavior)
  const filteredRecords = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return records;
    return records.filter(
      (r) =>
        (r.t || "").toLowerCase().includes(q) ||
        (r.g || "").toLowerCase().includes(q)
    );
  }, [records, searchQuery]);

  const filteredLiveTv = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return liveTv;
    return liveTv.filter((ch) => ch.t.toLowerCase().includes(q));
  }, [liveTv, searchQuery]);

  const tabs: { id: VideoSectionType; label: string }[] = [
    { id: "main_page", label: "Home" },
    { id: "bollywood", label: "Bollywood" },
    { id: "hollywood", label: "Hollywood" },
    { id: "series", label: "Series" },
    { id: "live_tv", label: "LiveTV" },
  ];

  return (
    <div className="max-w-6xl mx-auto px-4 py-6 space-y-6 pb-20">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-zinc-800 pb-4">
        <div className="flex items-center gap-2">
          <Film className="w-6 h-6 text-amber-400" />
          <span className="text-xl font-bold tracking-tight">PikaShow</span>
        </div>

        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-zinc-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full bg-zinc-900 border border-zinc-800 rounded-lg pl-9 pr-3 py-1.5 text-sm focus:outline-none focus:border-amber-400"
          />
        </div>
      </header>

      <nav className="flex items-center gap-2 overflow-x-auto pb-1">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-1.5 rounded-full text-sm font-medium transition-colors ${
              activeTab === tab.id
                ? "bg-amber-400 text-zinc-950 font-semibold"
                : "bg-zinc-900 text-zinc-300 hover:bg-zinc-800"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      {activeTab === "live_tv" ? (
        <section className="space-y-3">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Radio className="w-5 h-5 text-red-500" /> LiveTV
          </h2>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
            {filteredLiveTv.map((ch) => (
              <div
                key={ch.s}
                onClick={() => router.push(`/watch/live-${ch.s}`)}
                className="bg-zinc-900 border border-zinc-800 rounded-xl overflow-hidden cursor-pointer hover:ring-2 hover:ring-amber-400 transition-all"
              >
                <div className="aspect-video bg-zinc-800 relative">
                  {ch.c ? (
                    <img
                      src={ch.c}
                      alt={ch.t}
                      className="w-full h-full object-cover"
                      onError={(e) => {
                        e.currentTarget.style.display = "none";
                      }}
                    />
                  ) : null}
                  <span className="absolute top-2 left-2 px-2 py-0.5 bg-red-600 text-[10px] font-bold rounded uppercase">
                    LIVE
                  </span>
                </div>
                <div className="p-3">
                  <h3 className="text-sm font-semibold text-zinc-100 truncate">{ch.t}</h3>
                </div>
              </div>
            ))}
          </div>
        </section>
      ) : (
        <section className="space-y-3">
          <h2 className="text-lg font-semibold capitalize">
            {tabs.find((t) => t.id === activeTab)?.label} ({filteredRecords.length})
            {loading && <span className="ml-2 text-xs text-zinc-400 font-normal">Loading...</span>}
          </h2>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
            {filteredRecords.slice(0, visibleCount).map((item, idx) => (
              <MediaCard
                key={`${item.so ?? item.t}-${idx}`}
                item={item}
                onSelect={(m) =>
                  router.push(
                    `/detail/${m.so ?? encodeURIComponent(m.t)}?section=${m._section || activeTab}`
                  )
                }
              />
            ))}
          </div>
          {filteredRecords.length > visibleCount && (
            <div className="flex justify-center pt-4">
              <button
                onClick={() => setVisibleCount((c) => c + 48)}
                className="px-6 py-2 bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 rounded-lg text-sm font-medium text-zinc-200"
              >
                Load more ({filteredRecords.length - visibleCount} remaining)
              </button>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
