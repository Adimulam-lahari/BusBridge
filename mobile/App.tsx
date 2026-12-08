
import React, { useState, useEffect } from 'react';

import {
  StyleSheet,
  Text,
  View,
  TextInput,
  TouchableOpacity,
  ScrollView,
  StatusBar,
  Alert,
  ActivityIndicator,
  Keyboard,
  Platform,
} from 'react-native';

import {
  SafeAreaProvider,
  SafeAreaView,
} from 'react-native-safe-area-context';

import DateTimePicker from
  '@react-native-community/datetimepicker';

import {
  searchStops,
  searchJourneys,
  BusStop,
  Journey,
} from './services/api';

// DATE AND TIME HELPERS

function formatDate(date: Date): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');

  return `${year}-${month}-${day}`;
}

function formatDeparture(date: Date): string {
  const hours = String(date.getHours()).padStart(2, '0');
  const minutes = String(date.getMinutes()).padStart(2, '0');

  return `${hours}:${minutes}`;
}

function formatTime(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const days = Math.floor(hours / 24);

  const time =
    String(hours % 24).padStart(2, '0') +
    ':' +
    String(minutes).padStart(2, '0');

  return days > 0 ? `${time} (+${days} day)` : time;
}

function formatMinutes(minutes: number): string {
  if (minutes === 0) {
    return '0 min';
  }

  if (minutes > 0 && minutes < 1) {
    return '< 1 min';
  }

  return `${Math.round(minutes)} min`;
}

export default function App() {
  const [source, setSource] = useState('');
  const [destination, setDestination] = useState('');

  const [selectedDate, setSelectedDate] =
    useState(new Date());

  const [departNow, setDepartNow] = useState(true);

  const [pickerMode, setPickerMode] = useState<
    'date' | 'time' | null
  >(null);

  const [maxTransfers, setMaxTransfers] = useState(2);

  const [activeField, setActiveField] = useState<
    'source' | 'destination' | null
  >(null);

  const [suggestions, setSuggestions] =
    useState<BusStop[]>([]);

  const [suggestionLoading, setSuggestionLoading] =
    useState(false);

  const [suggestionError, setSuggestionError] =
    useState('');

  const [journeys, setJourneys] =
    useState<Journey[]>([]);

  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [error, setError] = useState('');
  const [resultTitle, setResultTitle] = useState('');

  const activeQuery =
    activeField === 'source'
      ? source
      : activeField === 'destination'
        ? destination
        : '';

  // KEEP DEPART NOW TIME UPDATED

  useEffect(() => {
    if (!departNow) {
      return;
    }

    const timer = setInterval(() => {
      setSelectedDate(new Date());
    }, 15000);

    return () => clearInterval(timer);
  }, [departNow]);

  // STOP AUTOCOMPLETE

  useEffect(() => {
    let cancelled = false;

    setSuggestions([]);
    setSuggestionLoading(false);
    setSuggestionError('');

    if (!activeField || activeQuery.trim().length < 2) {
      return;
    }

    setSuggestionLoading(true);

    const timer = setTimeout(async () => {
      try {
        const stops = await searchStops(activeQuery);

        const uniqueStops = Array.from(
          new Map(
            stops.map((stop) => [stop.stop_name, stop])
          ).values()
        );

        if (!cancelled) {
          setSuggestions(uniqueStops);
        }
      } catch {
        if (!cancelled) {
          setSuggestionError(
            'Unable to load stop suggestions.'
          );
        }
      } finally {
        if (!cancelled) {
          setSuggestionLoading(false);
        }
      }
    }, 350);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [activeField, activeQuery]);

  const selectStop = (stop: BusStop) => {
    if (activeField === 'source') {
      setSource(stop.stop_name);
    } else {
      setDestination(stop.stop_name);
    }

    setActiveField(null);
    setSuggestions([]);
    Keyboard.dismiss();
  };

  const swapStops = () => {
    setSource(destination);
    setDestination(source);
    setActiveField(null);
    setSuggestions([]);
  };

  // DATE AND TIME SELECTION

  const selectDepartNow = () => {
    setDepartNow(true);
    setSelectedDate(new Date());
    setPickerMode(null);
  };

  const openPicker = (mode: 'date' | 'time') => {
    Keyboard.dismiss();
    setActiveField(null);
    setPickerMode(mode);
  };

  const handlePickerChange = (
    event: { type: string },
    value?: Date
  ) => {
    if (Platform.OS === 'android') {
      setPickerMode(null);
    }

    if (event.type === 'dismissed' || !value) {
      return;
    }

    const updated = new Date(selectedDate);

    if (pickerMode === 'date') {
      updated.setFullYear(
        value.getFullYear(),
        value.getMonth(),
        value.getDate()
      );
    } else {
      updated.setHours(
        value.getHours(),
        value.getMinutes(),
        0,
        0
      );
    }

    setDepartNow(false);
    setSelectedDate(updated);
  };

  // JOURNEY SEARCH

  const findJourney = async () => {
    if (
      source.trim().length < 2 ||
      destination.trim().length < 2
    ) {
      Alert.alert(
        'Missing details',
        'Please enter your source and destination.'
      );
      return;
    }

    if (
      source.trim().toLowerCase() ===
      destination.trim().toLowerCase()
    ) {
      Alert.alert(
        'Invalid journey',
        'Source and destination must be different.'
      );
      return;
    }

    const journeyDate = departNow
      ? new Date()
      : new Date(selectedDate);

    const currentMinute = new Date();
    currentMinute.setSeconds(0, 0);

    journeyDate.setSeconds(0, 0);

    if (journeyDate < currentMinute) {
      Alert.alert(
        'Invalid departure',
        'Please select a current or future departure time.'
      );
      return;
    }

    Keyboard.dismiss();
    setActiveField(null);
    setSuggestions([]);
    setPickerMode(null);

    setLoading(true);
    setError('');
    setJourneys([]);
    setSearched(false);

    try {
      const response = await searchJourneys(
        source,
        destination,
        formatDate(journeyDate),
        formatDeparture(journeyDate),
        maxTransfers
      );

      setJourneys(response.journeys);

      setResultTitle(
        `${response.source} → ${response.destination}\n` +
        `${response.travel_date} · ` +
        `${response.requested_departure}`
      );

      setSearched(true);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to connect to BusBridge.'
      );
    } finally {
      setLoading(false);
    }
  };

  // AUTOCOMPLETE UI

  const renderSuggestions = (
    field: 'source' | 'destination'
  ) => {
    if (activeField !== field) {
      return null;
    }

    if (suggestionLoading) {
      return (
        <ActivityIndicator
          color="#175c48"
          style={{ marginVertical: 10 }}
        />
      );
    }

    if (suggestionError) {
      return (
        <Text style={styles.errorText}>
          {suggestionError}
        </Text>
      );
    }

    if (suggestions.length === 0) {
      return null;
    }

    return (
      <View style={styles.suggestions}>
        {suggestions.slice(0, 8).map((stop) => (
          <TouchableOpacity
            key={stop.stop_id}
            style={styles.suggestionItem}
            onPress={() => selectStop(stop)}
          >
            <Text style={styles.suggestionText}>
              {stop.stop_name}
            </Text>
          </TouchableOpacity>
        ))}
      </View>
    );
  };

  // JOURNEY RESULTS

  const renderJourney = (
    journey: Journey,
    index: number
  ) => (
    <View key={index} style={styles.journeyCard}>
      <View style={styles.journeyHeader}>
        <View>
          <Text style={styles.smallLabel}>
            OPTION {index + 1}
          </Text>

          <Text style={styles.journeyDuration}>
            {formatMinutes(journey.total_journey_minutes)}
          </Text>
        </View>

        <View style={styles.badge}>
          <Text style={styles.badgeText}>
            {journey.transfers === 0
              ? 'Direct'
              : `${journey.transfers} ${
                  journey.transfers === 1
                    ? 'transfer'
                    : 'transfers'
                }`}
          </Text>
        </View>
      </View>

      <View style={styles.journeyTiming}>
        <View>
          <Text style={styles.smallLabel}>DEPARTURE</Text>
          <Text style={styles.timeText}>
            {formatTime(
              journey.legs[0].departure_seconds
            )}
          </Text>
        </View>

        <Text style={styles.arrow}>→</Text>

        <View>
          <Text style={styles.smallLabel}>ARRIVAL</Text>
          <Text style={styles.timeText}>
            {formatTime(journey.arrival_seconds)}
          </Text>
        </View>
      </View>

      {journey.legs.map((leg, legIndex) => (
        <View key={`${leg.trip_id}-${legIndex}`}>
          {legIndex > 0 && (
            <View style={styles.transferBox}>
              <Text style={styles.transferTitle}>
                Change bus at {leg.boarding_stop}
              </Text>

              <Text style={styles.transferDescription}>
                Wait approximately{' '}
                {formatMinutes(
                  (leg.transfer_waiting_seconds ?? 0) / 60
                )}
              </Text>
            </View>
          )}

          <View style={styles.legCard}>
            <View style={styles.legHeader}>
              <Text style={styles.busNumber}>
                {leg.bus_number}
              </Text>

              <Text style={styles.legNumber}>
                Bus {legIndex + 1}
              </Text>
            </View>

            <View style={styles.stopRow}>
              <View style={styles.stopDot} />

              <View style={styles.stopDetails}>
                <Text style={styles.smallLabel}>
                  BOARD AT
                </Text>

                <Text style={styles.stopName}>
                  {leg.boarding_stop}
                </Text>
              </View>

              <Text style={styles.stopTime}>
                {formatTime(leg.departure_seconds)}
              </Text>
            </View>

            <View style={styles.routeLine}>
              <Text style={styles.intermediateStops}>
                {leg.intermediate_stops} intermediate stops
              </Text>
            </View>

            <View style={styles.stopRow}>
              <View style={styles.destinationDot} />

              <View style={styles.stopDetails}>
                <Text style={styles.smallLabel}>
                  GET OFF AT
                </Text>

                <Text style={styles.stopName}>
                  {leg.destination_stop}
                </Text>
              </View>

              <Text style={styles.stopTime}>
                {formatTime(leg.arrival_seconds)}
              </Text>
            </View>
          </View>
        </View>
      ))}

      <View style={styles.summaryRow}>
        {[
          {
            label: 'Initial wait',
            value: journey.initial_waiting_minutes,
          },
          {
            label: 'Bus travel',
            value: journey.bus_travel_minutes,
          },
          {
            label: 'Transfer wait',
            value: journey.transfer_waiting_minutes,
          },
        ].map((item) => (
          <View key={item.label} style={styles.summaryItem}>
            <Text style={styles.summaryLabel}>
              {item.label}
            </Text>

            <Text style={styles.summaryValue}>
              {formatMinutes(item.value)}
            </Text>
          </View>
        ))}
      </View>
    </View>
  );

  // MAIN SCREEN

  return (
    <SafeAreaProvider>
      <SafeAreaView style={styles.container}>
        <StatusBar barStyle="light-content" />

        <View style={styles.header}>
          <Text style={styles.logo}>BusBridge</Text>

          <Text style={styles.headerSubtitle}>
            Bengaluru Public Transport
          </Text>
        </View>

        <ScrollView
          style={styles.body}
          contentContainerStyle={styles.content}
          keyboardShouldPersistTaps="handled"
        >
          <Text style={styles.heading}>
            Where are you going?
          </Text>

          <Text style={styles.subtitle}>
            Plan your everyday bus journey.
          </Text>

          <View style={styles.card}>
            <Text style={styles.label}>FROM</Text>

            <TextInput
              style={styles.input}
              placeholder="Enter boarding stop"
              placeholderTextColor="#84918c"
              value={source}
              editable={!loading}
              onFocus={() => setActiveField('source')}
              onChangeText={(value) => {
                setSource(value);
                setActiveField('source');
              }}
            />

            {renderSuggestions('source')}

            <TouchableOpacity
              style={styles.swapButton}
              onPress={swapStops}
              disabled={loading}
            >
              <Text style={styles.swapText}>⇅ Swap</Text>
            </TouchableOpacity>

            <Text style={styles.label}>TO</Text>

            <TextInput
              style={styles.input}
              placeholder="Enter destination"
              placeholderTextColor="#84918c"
              value={destination}
              editable={!loading}
              onFocus={() => setActiveField('destination')}
              onChangeText={(value) => {
                setDestination(value);
                setActiveField('destination');
              }}
            />

            {renderSuggestions('destination')}

            <Text style={[styles.label, { marginTop: 24 }]}>
              WHEN ARE YOU TRAVELLING?
            </Text>

            <View style={styles.departureOptions}>
              <TouchableOpacity
                disabled={loading}
                style={[
                  styles.departureOption,
                  departNow && styles.selectedTransfer,
                ]}
                onPress={selectDepartNow}
              >
                <Text
                  style={[
                    styles.transferText,
                    departNow && styles.selectedTransferText,
                  ]}
                >
                  Depart now
                </Text>
              </TouchableOpacity>

              <TouchableOpacity
                disabled={loading}
                style={[
                  styles.departureOption,
                  !departNow && styles.selectedTransfer,
                ]}
                onPress={() => {
                  setDepartNow(false);
                  openPicker('date');
                }}
              >
                <Text
                  style={[
                    styles.transferText,
                    !departNow && styles.selectedTransferText,
                  ]}
                >
                  Plan ahead
                </Text>
              </TouchableOpacity>
            </View>

            <View style={styles.dateTimeRow}>
              <View style={styles.field}>
                <Text style={styles.label}>
                  TRAVEL DATE
                </Text>

                <TouchableOpacity
                  style={styles.input}
                  disabled={loading}
                  onPress={() => openPicker('date')}
                  accessibilityRole="button"
                  accessibilityLabel="Select travel date"
                >
                  <Text style={styles.pickerText}>
                    {formatDate(selectedDate)}
                  </Text>
                </TouchableOpacity>
              </View>

              <View style={styles.field}>
                <Text style={styles.label}>
                  DEPARTURE
                </Text>

                <TouchableOpacity
                  style={styles.input}
                  disabled={loading}
                  onPress={() => openPicker('time')}
                  accessibilityRole="button"
                  accessibilityLabel="Select departure time"
                >
                  <Text style={styles.pickerText}>
                    {formatDeparture(selectedDate)}
                  </Text>
                </TouchableOpacity>
              </View>
            </View>

            {pickerMode !== null && (
              <View>
                <DateTimePicker
                  value={selectedDate}
                  mode={pickerMode}
                  display="default"
                  is24Hour={true}
                  minimumDate={
                    pickerMode === 'date'
                      ? new Date(
                          new Date().setHours(0, 0, 0, 0)
                        )
                      : undefined
                  }
                  onChange={handlePickerChange}
                />

                {Platform.OS === 'ios' && (
                  <TouchableOpacity
                    style={styles.swapButton}
                    onPress={() => setPickerMode(null)}
                  >
                    <Text style={styles.swapText}>
                      Done
                    </Text>
                  </TouchableOpacity>
                )}
              </View>
            )}

            <Text style={styles.label}>
              MAXIMUM TRANSFERS
            </Text>

            <View style={styles.transferRow}>
              {[0, 1, 2].map((number) => (
                <TouchableOpacity
                  key={number}
                  disabled={loading}
                  style={[
                    styles.transferButton,
                    maxTransfers === number &&
                      styles.selectedTransfer,
                  ]}
                  onPress={() => setMaxTransfers(number)}
                >
                  <Text
                    style={[
                      styles.transferText,
                      maxTransfers === number &&
                        styles.selectedTransferText,
                    ]}
                  >
                    {number === 0 ? 'Direct' : number}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>

            <TouchableOpacity
              style={[
                styles.searchButton,
                loading && { opacity: 0.7 },
              ]}
              disabled={loading}
              onPress={findJourney}
            >
              {loading ? (
                <ActivityIndicator color="#ffffff" />
              ) : (
                <Text style={styles.searchButtonText}>
                  Find my bus
                </Text>
              )}
            </TouchableOpacity>
          </View>

          {loading && (
            <View style={styles.messageBox}>
              <ActivityIndicator
                size="large"
                color="#175c48"
              />

              <Text style={styles.messageText}>
                Finding the best bus journeys...
              </Text>

              <Text style={styles.note}>
                The first search may take a little longer.
              </Text>
            </View>
          )}

          {!!error && (
            <View style={styles.errorBox}>
              <Text style={styles.errorTitle}>
                Unable to find journeys
              </Text>

              <Text style={styles.errorText}>
                {error}
              </Text>
            </View>
          )}

          {searched && !loading && (
            <View style={styles.results}>
              <Text style={styles.resultsTitle}>
                Available journeys
              </Text>

              <Text style={styles.resultsSubtitle}>
                {resultTitle}
              </Text>

              <Text style={styles.resultsSubtitle}>
                {journeys.length} journey option(s)
              </Text>

              {journeys.length === 0 ? (
                <View style={styles.messageBox}>
                  <Text style={styles.messageText}>
                    No journeys found.
                  </Text>

                  <Text style={styles.note}>
                    Try another departure time or allow
                    more transfers.
                  </Text>
                </View>
              ) : (
                journeys.map(renderJourney)
              )}
            </View>
          )}

          <Text style={styles.note}>
            Journey timings are based on scheduled BMTC
            transit data, not live bus locations.
          </Text>

          <Text style={styles.footer}>
            BusBridge · Your city. Your journey.
          </Text>
        </ScrollView>
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

// STYLES

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#175c48',
  },

  body: {
    flex: 1,
    backgroundColor: '#f3f6f4',
  },

  header: {
    backgroundColor: '#175c48',
    paddingHorizontal: 24,
    paddingVertical: 22,
  },

  logo: {
    fontSize: 30,
    fontWeight: 'bold',
    color: '#ffffff',
  },

  headerSubtitle: {
    color: '#d4e9df',
    fontSize: 13,
    marginTop: 4,
  },

  content: {
    padding: 20,
    paddingBottom: 40,
  },

  heading: {
    fontSize: 27,
    fontWeight: 'bold',
    color: '#175c48',
    marginTop: 12,
  },

  subtitle: {
    color: '#64748b',
    fontSize: 15,
    marginTop: 8,
    marginBottom: 24,
  },

  card: {
    backgroundColor: '#ffffff',
    borderRadius: 18,
    padding: 20,
    elevation: 3,
  },

  label: {
    fontSize: 12,
    fontWeight: '600',
    color: '#53665d',
    marginBottom: 8,
  },

  input: {
    backgroundColor: '#f8faf9',
    borderWidth: 1,
    borderColor: '#dce5df',
    borderRadius: 10,
    paddingHorizontal: 14,
    paddingVertical: 14,
    fontSize: 15,
    color: '#24382e',
  },

  pickerText: {
    fontSize: 15,
    color: '#24382e',
    fontWeight: '500',
  },

  suggestions: {
    backgroundColor: '#ffffff',
    borderWidth: 1,
    borderColor: '#dce5df',
    borderRadius: 10,
    marginTop: 5,
    overflow: 'hidden',
  },

  suggestionItem: {
    padding: 14,
    borderBottomWidth: 1,
    borderBottomColor: '#edf2ef',
  },

  suggestionText: {
    color: '#24382e',
    fontSize: 14,
  },

  swapButton: {
    alignSelf: 'flex-end',
    paddingVertical: 10,
    paddingHorizontal: 8,
  },

  swapText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#175c48',
  },

  departureOptions: {
    flexDirection: 'row',
    gap: 10,
  },

  departureOption: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#dce5df',
    borderRadius: 10,
    paddingVertical: 13,
    alignItems: 'center',
  },

  dateTimeRow: {
    flexDirection: 'row',
    gap: 12,
    marginVertical: 22,
  },

  field: {
    flex: 1,
  },

  transferRow: {
    flexDirection: 'row',
    gap: 10,
    marginBottom: 24,
  },

  transferButton: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#dce5df',
    borderRadius: 10,
    paddingVertical: 12,
    alignItems: 'center',
  },

  selectedTransfer: {
    backgroundColor: '#dceee4',
    borderColor: '#175c48',
  },

  transferText: {
    color: '#64748b',
    fontSize: 15,
  },

  selectedTransferText: {
    color: '#175c48',
    fontWeight: 'bold',
  },

  searchButton: {
    backgroundColor: '#175c48',
    borderRadius: 12,
    paddingVertical: 16,
    alignItems: 'center',
  },

  searchButtonText: {
    color: '#ffffff',
    fontSize: 17,
    fontWeight: 'bold',
  },

  messageBox: {
    backgroundColor: '#ffffff',
    borderRadius: 14,
    padding: 24,
    alignItems: 'center',
    marginTop: 20,
  },

  messageText: {
    color: '#175c48',
    fontSize: 16,
    fontWeight: '600',
    textAlign: 'center',
    marginTop: 12,
  },

  errorBox: {
    backgroundColor: '#fff1f1',
    borderRadius: 12,
    padding: 16,
    marginTop: 20,
  },

  errorTitle: {
    color: '#a12828',
    fontSize: 16,
    fontWeight: 'bold',
    marginBottom: 8,
  },

  errorText: {
    color: '#a12828',
    fontSize: 13,
    lineHeight: 20,
    marginTop: 5,
  },

  results: {
    marginTop: 28,
  },

  resultsTitle: {
    color: '#175c48',
    fontSize: 23,
    fontWeight: 'bold',
  },

  resultsSubtitle: {
    color: '#64748b',
    fontSize: 13,
    marginTop: 6,
    marginBottom: 10,
    lineHeight: 20,
  },

  journeyCard: {
    backgroundColor: '#ffffff',
    borderRadius: 18,
    padding: 18,
    marginBottom: 20,
    elevation: 2,
  },

  journeyHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },

  journeyDuration: {
    color: '#175c48',
    fontSize: 30,
    fontWeight: 'bold',
    marginTop: 4,
  },

  badge: {
    backgroundColor: '#dceee4',
    borderRadius: 20,
    paddingHorizontal: 12,
    paddingVertical: 7,
  },

  badgeText: {
    color: '#175c48',
    fontSize: 12,
    fontWeight: 'bold',
  },

  journeyTiming: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: '#f3f6f4',
    borderRadius: 12,
    padding: 15,
    marginVertical: 18,
  },

  smallLabel: {
    color: '#64748b',
    fontSize: 11,
    fontWeight: '600',
    marginBottom: 4,
  },

  timeText: {
    color: '#24382e',
    fontSize: 21,
    fontWeight: 'bold',
  },

  arrow: {
    color: '#84918c',
    fontSize: 23,
  },

  legCard: {
    borderWidth: 1,
    borderColor: '#dce5df',
    borderRadius: 12,
    padding: 14,
    marginBottom: 12,
  },

  legHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 18,
  },

  busNumber: {
    backgroundColor: '#175c48',
    color: '#ffffff',
    fontWeight: 'bold',
    fontSize: 14,
    paddingHorizontal: 10,
    paddingVertical: 8,
    borderRadius: 7,
    flexShrink: 1,
  },

  legNumber: {
    color: '#64748b',
    fontSize: 12,
    marginLeft: 8,
  },

  stopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },

  stopDot: {
    width: 12,
    height: 12,
    borderRadius: 6,
    borderWidth: 3,
    borderColor: '#175c48',
  },

  destinationDot: {
    width: 12,
    height: 12,
    borderRadius: 6,
    backgroundColor: '#175c48',
  },

  stopDetails: {
    flex: 1,
  },

  stopName: {
    fontSize: 14,
    fontWeight: '600',
    color: '#24382e',
  },

  stopTime: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#175c48',
  },

  routeLine: {
    borderLeftWidth: 2,
    borderLeftColor: '#b6d5c6',
    marginLeft: 5,
    paddingLeft: 17,
    paddingVertical: 16,
    marginVertical: 5,
  },

  intermediateStops: {
    fontSize: 12,
    color: '#64748b',
  },

  transferBox: {
    backgroundColor: '#fff7e6',
    borderRadius: 10,
    padding: 12,
    marginBottom: 12,
  },

  transferTitle: {
    color: '#946200',
    fontWeight: 'bold',
    fontSize: 13,
  },

  transferDescription: {
    color: '#946200',
    fontSize: 12,
    marginTop: 5,
  },

  summaryRow: {
    flexDirection: 'row',
    borderTopWidth: 1,
    borderTopColor: '#e5ece7',
    paddingTop: 15,
    marginTop: 5,
  },

  summaryItem: {
    flex: 1,
    alignItems: 'center',
  },

  summaryLabel: {
    color: '#64748b',
    fontSize: 11,
    textAlign: 'center',
  },

  summaryValue: {
    color: '#24382e',
    fontSize: 15,
    fontWeight: 'bold',
    marginTop: 5,
  },

  note: {
    color: '#64748b',
    fontSize: 12,
    lineHeight: 19,
    marginTop: 20,
    textAlign: 'center',
  },

  footer: {
    color: '#84918c',
    fontSize: 12,
    marginTop: 30,
    textAlign: 'center',
  },
});
