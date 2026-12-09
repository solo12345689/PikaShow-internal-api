"use client";

import { Play } from "lucide-react";
import { VideoRecord } from "@/lib/api";

interface MediaCardProps {
  item: VideoRecord;
  onSelect: (item: VideoRecord) => void;
}

export function MediaCard({ item, onSelect }: MediaCardProps) {
  return (
    <div
      onClick={() => onSelect(item)}
      className="group relative bg-zinc-900 rounded-xl overflow-hidden cursor-pointer transition-transform duration-200 hover:scale-105 hover:ring-2 hover:ring-amber-400"
    >
      <div className="aspect-[2/3] relative bg-zinc-800">
        {item.c ? (
          <img
            src={item.c}
            alt={item.t}
            loading="lazy"
            className="w-full h-full object-cover"
            onError={(e) => {
              e.currentTarget.style.display = "none";
            }}
          />
        ) : null}
        <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-transparent to-transparent" />
        <div className="absolute inset-0 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity bg-black/40">
          <div className="p-3 bg-amber-400 rounded-full shadow-lg">
            <Play className="w-5 h-5 fill-zinc-950 text-zinc-950" />
          </div>
        </div>
        {item.tg && (
          <div className="absolute top-2 right-2 px-2 py-0.5 bg-black/75 rounded-md text-[10px] font-bold text-amber-400">
            {item.tg}
          </div>
        )}
      </div>
      <div className="p-3">
        <h3 className="text-sm font-semibold text-zinc-100 truncate">{item.t}</h3>
        <p className="text-xs text-zinc-400 mt-1 truncate">
          {item.y} • {item.g}
        </p>
      </div>
    </div>
  );
}
