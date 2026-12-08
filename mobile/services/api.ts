
const API_BASE_URL = 'http://192.168.0.101:8000';

export interface BusStop {
  stop_id: string;
  stop_name: string;
}

export interface StopSearchResponse {
  search: string;
  count: number;
  stops: BusStop[];
}

export interface JourneyLeg {
  bus_number: string;
  trip_id: string;
  boarding_stop: string;
  destination_stop: string;
  departure_seconds: number;
  arrival_seconds: number;
  intermediate_stops: number;
  transfer_waiting_seconds?: number;
}

export interface Journey {
  legs: JourneyLeg[];
  transfers: number;
  arrival_seconds: number;
  departure_time: string;
  arrival_time: string;
  initial_waiting_minutes: number;
  transfer_waiting_minutes: number;
  bus_travel_minutes: number;
  total_journey_minutes: number;
}

export interface JourneyResponse {
  source: string;
  destination: string;
  travel_date: string;
  requested_departure: string;
  max_transfers: number;
  database_revision: number;
  journey_count: number;
  search_time_seconds: number;
  journeys: Journey[];
}

async function apiRequest<T>(
  endpoint: string
): Promise<T> {
  const response = await fetch(
    `${API_BASE_URL}${endpoint}`
  );

  if (!response.ok) {
    const error = await response.json().catch(() => null);

    throw new Error(
      typeof error?.detail === 'string'
        ? error.detail
        : `Request failed: ${response.status}`
    );
  }

  return response.json();
}

export async function checkHealth() {
  return apiRequest<{
    status: string;
    service: string;
  }>('/health');
}

export async function searchStops(
  search: string
): Promise<BusStop[]> {
  if (search.trim().length < 2) {
    return [];
  }

  const params = new URLSearchParams({
    search: search.trim(),
    limit: '20',
  });

  const response =
    await apiRequest<StopSearchResponse>(
      `/api/stops?${params.toString()}`
    );

  return response.stops;
}

export async function searchJourneys(
  source: string,
  destination: string,
  travelDate: string,
  departureTime: string,
  maxTransfers: number
): Promise<JourneyResponse> {
  const params = new URLSearchParams({
    source: source.trim(),
    destination: destination.trim(),
    travel_date: travelDate,
    departure_time: departureTime,
    max_transfers: maxTransfers.toString(),
  });

  return apiRequest<JourneyResponse>(
    `/api/journeys?${params.toString()}`
  );
}
