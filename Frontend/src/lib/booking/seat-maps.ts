"use client";

import { useEffect, useState } from "react";

import { api, ApiError } from "../api/client";
import type { SeatMapsResponse } from "../types";

// One seat-map request per offer while the app is open: the travellers step
// asks early (to label its button) and the seat step reuses the answer instead
// of calling Duffel again. A failed request is forgotten so it can be retried.
const requests = new Map<string, Promise<SeatMapsResponse>>();

export function loadSeatMaps(offerId: string) {
  let request = requests.get(offerId);
  if (!request) {
    request = api<SeatMapsResponse>(`/offers/${offerId}/seat-maps`);
    request.catch(() => requests.delete(offerId));
    requests.set(offerId, request);
  }
  return request;
}

// Many airlines (or fares) offer no seat choice through Duffel: the answer is
// an empty list. A failed load counts as unavailable too, since booking still
// works and the airline assigns seats at check-in. Signed-out (401) stays
// "loading": the caller sends the user to log in when they move on.
export type SeatAvailability = "loading" | "available" | "unavailable";

export function seatsOffered(data: SeatMapsResponse) {
  return data.seat_maps.length > 0;
}

export function useSeatAvailability(offerId: string, enabled = true): SeatAvailability {
  const [state, setState] = useState<SeatAvailability>("loading");
  useEffect(() => {
    if (!enabled) return;
    let active = true;
    loadSeatMaps(offerId)
      .then((data) => active && setState(seatsOffered(data) ? "available" : "unavailable"))
      .catch((error: unknown) => {
        if (active && !(error instanceof ApiError && error.status === 401)) setState("unavailable");
      });
    return () => {
      active = false;
    };
  }, [offerId, enabled]);
  return state;
}
