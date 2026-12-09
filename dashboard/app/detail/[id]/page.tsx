"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft, Play } from "lucide-react";
import { mediaApi, SeriesSeason, VideoRecord, VideoSectionType } from "@/lib/api";

export default function DetailPage() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const section = (searchParams.get("section") as VideoSectionType) || "main_page";
  const [item, setItem] = useState<VideoRecord | null>(null);
  const [selectedSeason, setSelectedSeason] = useState<string>("");

  useEffect(() => {
    if (!params?.id) return;
    const decodedId = decodeURIComponent(params.id);
    // Lookup locally from the bulk /v1/api/videos catalog (no separate detail endpoint)
    mediaApi
      .getVideos(section)
      .then((res) => {
        const list: VideoRecord[] = res.records || res.series || [];
        const found = list.find(
          (r: VideoRecord) => String(r.so) === decodedId || r.t === decodedId
        );
        setItem(found || null);
      })
      .catch(console.error);
  }, [params?.id, section]);

  const seasons = useMemo(() => {
    if (!item?.detail) return [];
    return item.detail.filter((d): d is SeriesSeason => "season" in d);
  }, [item]);

  useEffect(() => {
    if (seasons.length > 0 && !selectedSeason) {
      setSelectedSeason(seasons[0].season);
    }
  }, [seasons, selectedSeason]);

  const activeSeason = useMemo(
    () => seasons.find((s) => s.season === selectedSeason) || seasons[0] || null,
    [seasons, selectedSeason]
  );

  const episodes = useMemo(() => {
    if (!activeSeason) return [];
    if (activeSeason.episodes && activeSeason.episodes.length > 0) {
      return activeSeason.episodes;
    }
    const count = activeSeason.episodes_count || 0;
    return Array.from({ length: count }, (_, i) => ({
      e: String(i + 1),
      clientUrls: item?.clientUrls || [],
    }));
  }, [activeSeason, item]);

  if (!item) {
    return <div className="max-w-4xl mx-auto p-6 text-zinc-400">Loading...</div>;
  }

  const itemId = item.so ?? encodeURIComponent(item.t);

  return (
    <div className="max-w-4xl mx-auto px-4 py-6 space-y-6">
      <button onClick={() => router.push("/")} className="flex items-center gap-2 text-sm text-zinc-400 hover:text-white">
        <ArrowLeft className="w-4 h-4" /> Back to Home
      </button>

      <div className="flex flex-col md:flex-row gap-6 bg-zinc-900 p-6 rounded-2xl border border-zinc-800">
        {item.c ? (
          <img
            src={item.c}
            alt={item.t}
            className="w-48 rounded-xl object-cover self-start"
            onError={(e) => {
              e.currentTarget.style.display = "none";
            }}
          />
        ) : (
          <div className="w-48 aspect-[2/3] rounded-xl bg-zinc-800 self-start" />
        )}
        <div className="space-y-4 flex-1">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold">{item.t}</h1>
              {item.tg && (
                <span className="px-2 py-0.5 bg-amber-400 text-zinc-950 text-xs font-bold rounded">
                  {item.tg}
                </span>
              )}
            </div>
            <p className="text-sm text-zinc-400 mt-1">
              {activeSeason?.year ?? item.y} • {item.g}
            </p>
          </div>

          {seasons.length > 0 ? (
            <div className="space-y-4 pt-2">
              <div className="space-y-2">
                <p className="text-xs text-zinc-400 uppercase tracking-wider">Seasons</p>
                <div className="flex flex-wrap gap-2">
                  {seasons.map((s) => (
                    <button
                      key={s.season}
                      onClick={() => setSelectedSeason(s.season)}
                      className={`px-4 py-1.5 rounded-lg text-sm font-semibold transition-colors ${
                        activeSeason?.season === s.season
                          ? "bg-amber-400 text-zinc-950"
                          : "bg-zinc-800 text-zinc-300 hover:bg-zinc-700"
                      }`}
                    >
                      Season {s.season}
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-2">
                <p className="text-xs text-zinc-400 uppercase tracking-wider">
                  Episodes ({episodes.length})
                </p>
                <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2">
                  {episodes.map((ep) => {
                    const srv = ep.clientUrls?.[0] || item.clientUrls?.[0];
                    return (
                      <button
                        key={ep.e}
                        disabled={!srv}
                        onClick={() =>
                          router.push(
                            `/watch/${itemId}?section=${section}&season=${encodeURIComponent(
                              activeSeason!.season
                            )}&episode=${encodeURIComponent(ep.e)}${
                              srv ? `&server=${encodeURIComponent(srv.label)}` : ""
                            }`
                          )
                        }
                        className="flex items-center justify-center gap-1.5 px-3 py-2 bg-zinc-800 hover:bg-amber-400 hover:text-zinc-950 disabled:opacity-40 text-zinc-100 rounded-lg text-sm font-medium transition-colors"
                      >
                        <Play className="w-3.5 h-3.5 fill-current" /> Episode {ep.e}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-2 pt-2">
              <p className="text-xs text-zinc-400 uppercase tracking-wider">Available Servers</p>
              <div className="flex flex-wrap gap-3">
                {(item.clientUrls || []).map((srv) => (
                  <button
                    key={srv.label}
                    onClick={() =>
                      router.push(
                        `/watch/${itemId}?section=${section}&server=${encodeURIComponent(srv.label)}`
                      )
                    }
                    className="flex items-center gap-2 px-5 py-2.5 bg-amber-400 hover:bg-amber-300 text-zinc-950 rounded-lg text-sm font-semibold"
                  >
                    <Play className="w-4 h-4 fill-zinc-950" /> {srv.label}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
