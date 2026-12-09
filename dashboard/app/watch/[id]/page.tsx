"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { VideoPlayer } from "@/components/VideoPlayer";
import { ClientUrl, LiveTvRecord, mediaApi, SeriesSeason, VideoRecord, VideoSectionType } from "@/lib/api";

export default function WatchPage() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const initialServer = searchParams.get("server");
  const seasonParam = searchParams.get("season");
  const episodeParam = searchParams.get("episode");
  const section = (searchParams.get("section") as VideoSectionType) || "main_page";
  const isLive = params?.id?.startsWith("live-");

  const [title, setTitle] = useState("");
  const [servers, setServers] = useState<ClientUrl[]>([]);
  const [selected, setSelected] = useState<ClientUrl | null>(null);

  useEffect(() => {
    if (!params?.id) return;
    if (isLive) {
      const channelId = Number(params.id.replace("live-", ""));
      mediaApi
        .getVideos("live_tv")
        .then((res) => {
          const ch = (res.tv || []).find((c: LiveTvRecord) => c.s === channelId);
          if (ch) {
            setTitle(ch.t);
            const srv = { label: "Live", url: ch.url };
            setServers([srv]);
            setSelected(srv);
          }
        })
        .catch(console.error);
    } else {
      const decodedId = decodeURIComponent(params.id);
      mediaApi
        .getVideos(section)
        .then((res) => {
          const list: VideoRecord[] = res.records || res.series || [];
          const item = list.find(
            (r: VideoRecord) => String(r.so) === decodedId || r.t === decodedId
          );
          if (item) {
            let resolvedServers = item.clientUrls || [];
            let displayTitle = item.t;

            if (seasonParam && episodeParam && Array.isArray(item.detail)) {
              const seasons = item.detail.filter((d): d is SeriesSeason => "season" in d);
              const matchedSeason = seasons.find((s) => s.season === seasonParam);
              const matchedEp = matchedSeason?.episodes?.find((e) => e.e === episodeParam);
              const merged = [...(matchedEp?.clientUrls || []), ...(item.clientUrls || [])];
              const seen = new Set<string>();
              resolvedServers = merged.filter((s) => {
                const k = `${s.label}:${s.url}`;
                if (seen.has(k)) return false;
                seen.add(k);
                return true;
              });
              displayTitle = `${item.t} • S${seasonParam} E${episodeParam}`;
            }

            setTitle(displayTitle);
            setServers(resolvedServers);
            const picked =
              resolvedServers.find((s: ClientUrl) => s.label === initialServer) ||
              resolvedServers[0] ||
              null;
            setSelected(picked);
          }
        })
        .catch(console.error);
    }
  }, [params?.id, isLive, initialServer, section, seasonParam, episodeParam]);

  return (
    <div className="max-w-5xl mx-auto px-4 py-6 space-y-4">
      <button
        onClick={() => router.push(isLive ? "/" : `/detail/${params?.id}?section=${section}`)}
        className="flex items-center gap-2 text-sm text-zinc-400 hover:text-white"
      >
        <ArrowLeft className="w-4 h-4" /> {isLive ? "Back to LiveTV" : "Back to Details"}
      </button>

      {selected ? (
        <VideoPlayer
          url={selected.url}
          title={title}
          servers={servers}
          selectedLabel={selected.label}
          onServerChange={setSelected}
          season={seasonParam}
          episode={episodeParam}
        />
      ) : (
        <div className="aspect-video bg-zinc-900 rounded-xl flex items-center justify-center text-zinc-400">
          Loading stream...
        </div>
      )}
    </div>
  );
}
