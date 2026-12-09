"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Hls from "hls.js";
import { ClientUrl, mediaApi, ResolvedStream } from "@/lib/api";

interface VideoPlayerProps {
  url: string;
  title: string;
  servers: ClientUrl[];
  selectedLabel: string;
  onServerChange: (server: ClientUrl) => void;
  season?: string | null;
  episode?: string | null;
}

interface QualityLevel {
  index: number;
  label: string;
}

export function VideoPlayer({
  url,
  title,
  servers,
  selectedLabel,
  onServerChange,
  season,
  episode,
}: VideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const hlsRef = useRef<Hls | null>(null);
  const failedServersRef = useRef<Set<string>>(new Set());

  const [resolved, setResolved] = useState<ResolvedStream | null>(null);
  const [resolving, setResolving] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [trackIndex, setTrackIndex] = useState(0);
  const [levels, setLevels] = useState<QualityLevel[]>([]);
  const [currentLevel, setCurrentLevel] = useState<number>(-1);

  const tryFailover = useCallback(
    (reason: string) => {
      failedServersRef.current.add(selectedLabel);
      const next = servers.find((s) => !failedServersRef.current.has(s.label));
      if (next) {
        onServerChange(next);
        return true;
      }
      setError(reason);
      return false;
    },
    [selectedLabel, servers, onServerChange]
  );

  useEffect(() => {
    setTrackIndex(0);
    setLevels([]);
    setCurrentLevel(-1);
  }, [url]);

  useEffect(() => {
    let cancelled = false;
    setResolving(true);
    setError(null);
    setResolved(null);

    mediaApi
      .resolveUrl(url, trackIndex, season, episode)
      .then((res) => {
        if (!cancelled) setResolved(res);
      })
      .catch((err) => {
        if (!cancelled) {
          const msg = err?.response?.data?.detail || err?.message || "Failed to resolve stream";
          tryFailover(msg);
        }
      })
      .finally(() => {
        if (!cancelled) setResolving(false);
      });

    return () => {
      cancelled = true;
    };
  }, [url, trackIndex, season, episode, tryFailover]);

  useEffect(() => {
    if (!resolved || resolved.type === "iframe") return;
    const video = videoRef.current;
    if (!video) return;

    if (resolved.type === "mp4") {
      video.src = resolved.url;
      video.play().catch(() => {});
      return;
    }

    const proxiedUrl = mediaApi.getProxyMediaUrl(
      resolved.url,
      resolved.referer,
      resolved.origin
    );

    if (Hls.isSupported()) {
      const hls = new Hls({ enableWorker: true });
      hlsRef.current = hls;
      hls.loadSource(proxiedUrl);
      hls.attachMedia(video);
      hls.on(Hls.Events.MANIFEST_PARSED, (_evt, data) => {
        const parsedLevels: QualityLevel[] = (data.levels || []).map((lvl, idx) => ({
          index: idx,
          label: lvl.height ? `${lvl.height}p` : `${Math.round((lvl.bitrate || 0) / 1000)}kbps`,
        }));
        setLevels(parsedLevels);
        setCurrentLevel(-1);
        video.play().catch(() => {});
      });
      hls.on(Hls.Events.ERROR, (_evt, data) => {
        if (data.fatal) {
          hls.destroy();
          hlsRef.current = null;
          tryFailover(`Playback error (${data.details})`);
        }
      });
      return () => {
        hls.destroy();
        hlsRef.current = null;
      };
    } else if (video.canPlayType("application/vnd.apple.mpegurl")) {
      video.src = proxiedUrl;
      video.play().catch(() => {});
    } else {
      setError("HLS playback is not supported in this browser");
    }
  }, [resolved, tryFailover]);

  const handleQualityChange = (levelIndex: number) => {
    setCurrentLevel(levelIndex);
    if (hlsRef.current) {
      hlsRef.current.currentLevel = levelIndex;
    }
  };

  return (
    <div className="w-full space-y-3">
      <div className="aspect-video w-full bg-black rounded-xl overflow-hidden border border-zinc-800 relative flex items-center justify-center">
        {resolving && (
          <div className="text-sm text-zinc-400">Resolving stream URL...</div>
        )}
        {!resolving && error && (
          <div className="text-sm text-red-400 px-4 text-center">{error}</div>
        )}
        {!resolving && !error && resolved?.type === "iframe" && (
          <iframe
            key={resolved.url}
            src={resolved.url}
            allow="autoplay; fullscreen; encrypted-media"
            allowFullScreen
            className="w-full h-full border-0"
          />
        )}
        {!resolving && !error && resolved && resolved.type !== "iframe" && (
          <video ref={videoRef} controls autoPlay className="w-full h-full" />
        )}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3 bg-zinc-900 px-4 py-3 rounded-xl border border-zinc-800">
        <h1 className="text-base font-semibold text-zinc-100">{title}</h1>
        <div className="flex flex-wrap items-center gap-3">
          {levels.length > 1 && (
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-zinc-400">Quality:</span>
              <select
                value={currentLevel}
                onChange={(e) => handleQualityChange(Number(e.target.value))}
                className="bg-zinc-800 text-zinc-200 text-xs rounded-md px-2 py-1 border border-zinc-700 focus:outline-none focus:border-amber-400"
              >
                <option value={-1}>Auto</option>
                {levels.map((lvl) => (
                  <option key={lvl.index} value={lvl.index}>
                    {lvl.label}
                  </option>
                ))}
              </select>
            </div>
          )}
          {resolved?.tracks && resolved.tracks.length > 1 && (
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-zinc-400">Audio:</span>
              {resolved.tracks.map((track, idx) => (
                <button
                  key={`${track}-${idx}`}
                  onClick={() => setTrackIndex(idx)}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
                    (resolved.trackIndex ?? 0) === idx
                      ? "bg-emerald-500 text-zinc-950 font-semibold"
                      : "bg-zinc-800 text-zinc-300 hover:bg-zinc-700"
                  }`}
                >
                  {track}
                </button>
              ))}
            </div>
          )}
          <div className="flex items-center gap-2">
            <span className="text-xs text-zinc-400">Server:</span>
            {servers.map((srv) => (
              <button
                key={srv.label}
                onClick={() => {
                  failedServersRef.current.clear();
                  onServerChange(srv);
                }}
                className={`px-3 py-1 rounded-md text-xs font-medium transition-colors ${
                  selectedLabel === srv.label
                    ? "bg-amber-400 text-zinc-950 font-semibold"
                    : "bg-zinc-800 text-zinc-300 hover:bg-zinc-700"
                }`}
              >
                {srv.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
