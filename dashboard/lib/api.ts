import axios from "axios";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
});

export interface ClientUrl {
  label: string;
  url: string;
}

export interface SeriesEpisode {
  e: string;
  clientUrls?: ClientUrl[];
}

export interface SeriesSeason {
  season: string;
  year?: number;
  episodes_count?: number;
  episodes?: SeriesEpisode[];
}

export interface VideoRecord {
  so?: number;
  t: string;
  y: number;
  g: string;
  c: string;
  tg?: string;
  detail: (SeriesSeason | { url: string })[];
  clientUrls?: ClientUrl[];
  _section?: VideoSectionType;
}

export interface LiveTvRecord {
  s: number;
  t: string;
  url: string;
  c: string;
  ca: number;
}

export type VideoSectionType = "main_page" | "bollywood" | "hollywood" | "series" | "live_tv";

const SECTION_ENDPOINT: Record<VideoSectionType, string> = {
  main_page: "/home",
  bollywood: "/bollywood",
  hollywood: "/hollywood",
  series: "/series",
  live_tv: "/live-tv",
};

const sectionCache = new Map<VideoSectionType, Promise<any>>();

export interface ResolvedStream {
  type: "hls" | "mp4" | "iframe";
  url: string;
  referer?: string;
  origin?: string;
  tracks?: string[];
  trackIndex?: number;
}

export const mediaApi = {
  reportInit: async () =>
    (await api.get("/v1/api/report", { params: { event: "init", channel: "pikashow" } })).data,
  getFlash: async () => (await api.get("/v1/api/flash")).data,
  getVideos: async (type: VideoSectionType) => {
    const cached = sectionCache.get(type);
    if (cached) return cached;
    const req = api
      .get(SECTION_ENDPOINT[type])
      .then((res) => res.data)
      .catch((err) => {
        sectionCache.delete(type);
        throw err;
      });
    sectionCache.set(type, req);
    return req;
  },
  resolveUrl: async (
    url: string,
    trackIndex = 0,
    season?: string | null,
    episode?: string | null
  ): Promise<ResolvedStream> => {
    const params: Record<string, string | number> = { url, track_index: trackIndex };
    if (season) params.season = season;
    if (episode) params.episode = episode;
    return (await api.get("/resolve", { params })).data;
  },
  getProxyMediaUrl: (url: string, referer?: string, origin?: string) => {
    const params = new URLSearchParams({ url });
    if (referer) params.set("referer", referer);
    if (origin) params.set("origin", origin);
    return `${API_BASE_URL}/proxy-media?${params.toString()}`;
  },
};
