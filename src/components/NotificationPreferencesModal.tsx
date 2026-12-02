import React, { useState, useEffect } from 'react';
import { X, Moon, Clock, Sliders, BellOff } from 'lucide-react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  getNotificationPreferences,
  updateNotificationPreferences,
} from '../api/notifications';
import { toast } from 'sonner';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

const TIMEZONES = [
  'UTC',
  'America/New_York',
  'America/Chicago',
  'America/Denver',
  'America/Los_Angeles',
  'Asia/Tashkent',
];

export function NotificationPreferencesModal({ isOpen, onClose }: Props) {
  const queryClient = useQueryClient();

  const { data: pref, isLoading } = useQuery({
    queryKey: ['notifications', 'preferences'],
    queryFn: getNotificationPreferences,
    enabled: isOpen,
  });

  const [quietHoursEnabled, setQuietHoursEnabled] = useState(false);
  const [quietHoursStart, setQuietHoursStart] = useState('22:00');
  const [quietHoursEnd, setQuietHoursEnd] = useState('07:00');
  const [timezone, setTimezone] = useState('UTC');
  const [digestMode, setDigestMode] = useState(false);

  useEffect(() => {
    if (pref) {
      setQuietHoursEnabled(pref.quiet_hours_enabled);
      setQuietHoursStart(pref.quiet_hours_start || '22:00');
      setQuietHoursEnd(pref.quiet_hours_end || '07:00');
      setTimezone(pref.timezone || 'UTC');
      setDigestMode(pref.digest_mode);
    }
  }, [pref]);

  const updateMutation = useMutation({
    mutationFn: updateNotificationPreferences,
    onSuccess: () => {
      toast.success('Notification preferences updated');
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      onClose();
    },
    onError: (err: Error) => {
      toast.error(err.message || 'Failed to update preferences');
    },
  });

  const snoozeMutation = useMutation({
    mutationFn: (minutes: number) => updateNotificationPreferences({ snooze_minutes: minutes }),
    onSuccess: (_, minutes) => {
      if (minutes > 0) {
        toast.success(`Notifications snoozed for ${minutes} minutes`);
      } else {
        toast.success('Notifications un-snoozed');
      }
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
    },
  });

  if (!isOpen) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    updateMutation.mutate({
      quiet_hours_enabled: quietHoursEnabled,
      quiet_hours_start: quietHoursStart,
      quiet_hours_end: quietHoursEnd,
      timezone,
      digest_mode: digestMode,
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--color-ink)]/40 p-4 animate-backdrop-in">
      <div className="bg-[var(--color-bg)] w-full max-w-lg rounded-xl border border-[var(--color-border)] flex flex-col max-h-[85vh] animate-panel-in">
        {/* Header */}
        <div className="flex items-center justify-between p-5 border-b border-[var(--color-border)]">
          <div className="flex items-center gap-2">
            <Sliders size={18} className="text-[var(--color-ink)]" />
            <h3 className="font-bold text-base text-[var(--color-ink)]">
              Notification &amp; Alert Preferences
            </h3>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-[var(--color-grey)] hover:text-[var(--color-ink)] transition-colors"
          >
            <X size={18} />
          </button>
        </div>

        {/* Content */}
        <form onSubmit={handleSubmit} className="p-5 overflow-y-auto space-y-5 text-xs">
          {isLoading ? (
            <div className="py-8 text-center text-[var(--color-grey)]">Loading preferences…</div>
          ) : (
            <>
              {/* Quiet Hours Section */}
              <div className="p-4 rounded-xl bg-[var(--color-bg-sub)] border border-[var(--color-border)] space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Moon size={16} className="text-[var(--color-ink)]" />
                    <div>
                      <div className="font-semibold text-[var(--color-ink)]">Quiet Hours Schedule</div>
                      <div className="text-[11px] text-[var(--color-grey)]">
                        Mutes external alerts (critical emergencies always bypass)
                      </div>
                    </div>
                  </div>
                  <input
                    type="checkbox"
                    checked={quietHoursEnabled}
                    onChange={(e) => setQuietHoursEnabled(e.target.checked)}
                    className="w-4 h-4 rounded-lg border-[var(--color-border)] accent-[var(--color-ink)] cursor-pointer"
                  />
                </div>

                {quietHoursEnabled && (
                  <div className="pt-2 grid grid-cols-2 gap-3">
                    <div>
                      <label className="block mb-1 font-medium text-[var(--color-ink)]">
                        Starts At
                      </label>
                      <input
                        type="time"
                        value={quietHoursStart}
                        onChange={(e) => setQuietHoursStart(e.target.value)}
                        className="w-full px-3 py-1.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] outline-none"
                      />
                    </div>
                    <div>
                      <label className="block mb-1 font-medium text-[var(--color-ink)]">
                        Ends At
                      </label>
                      <input
                        type="time"
                        value={quietHoursEnd}
                        onChange={(e) => setQuietHoursEnd(e.target.value)}
                        className="w-full px-3 py-1.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] outline-none"
                      />
                    </div>
                  </div>
                )}

                <div>
                  <label className="block mb-1 font-medium text-[var(--color-ink)]">
                    Local Timezone
                  </label>
                  <select
                    value={timezone}
                    onChange={(e) => setTimezone(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] outline-none"
                  >
                    {TIMEZONES.map((tz) => (
                      <option key={tz} value={tz}>
                        {tz}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Digest Mode */}
              <div className="p-4 rounded-xl bg-[var(--color-bg-sub)] border border-[var(--color-border)] flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Clock size={16} className="text-[var(--color-ink)]" />
                  <div>
                    <div className="font-semibold text-[var(--color-ink)]">Digest Mode</div>
                    <div className="text-[11px] text-[var(--color-grey)]">
                      Batch non-critical updates into scheduled summaries
                    </div>
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={digestMode}
                  onChange={(e) => setDigestMode(e.target.checked)}
                  className="w-4 h-4 rounded-lg border-[var(--color-border)] accent-[var(--color-ink)] cursor-pointer"
                />
              </div>

              {/* Quick Snooze */}
              <div className="p-4 rounded-xl bg-[var(--color-bg-sub)] border border-[var(--color-border)] space-y-2">
                <div className="flex items-center gap-2 font-semibold text-[var(--color-ink)]">
                  <BellOff size={16} /> Quick Snooze Alerts
                </div>
                <div className="text-[11px] text-[var(--color-grey)]">
                  Temporarily pause incoming alerts across all channels
                </div>
                <div className="flex items-center gap-2 pt-1 flex-wrap">
                  <button
                    type="button"
                    onClick={() => snoozeMutation.mutate(60)}
                    disabled={snoozeMutation.isPending}
                    className="px-2.5 py-1.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] hover:bg-[var(--color-hover)] transition-colors font-medium"
                  >
                    1 Hour
                  </button>
                  <button
                    type="button"
                    onClick={() => snoozeMutation.mutate(240)}
                    disabled={snoozeMutation.isPending}
                    className="px-2.5 py-1.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] hover:bg-[var(--color-hover)] transition-colors font-medium"
                  >
                    4 Hours
                  </button>
                  <button
                    type="button"
                    onClick={() => snoozeMutation.mutate(0)}
                    disabled={snoozeMutation.isPending}
                    className="px-2.5 py-1.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-grey)] hover:text-[var(--color-ink)] transition-colors font-medium"
                  >
                    Reset Snooze
                  </button>
                </div>
              </div>

              {/* Action Buttons */}
              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={onClose}
                  className="px-4 py-2 rounded-lg border border-[var(--color-border)] text-[var(--color-grey)] hover:text-[var(--color-ink)] font-semibold transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={updateMutation.isPending}
                  className="px-4 py-2 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold hover:opacity-80 transition-opacity disabled:opacity-40"
                >
                  {updateMutation.isPending ? 'Saving…' : 'Save Preferences'}
                </button>
              </div>
            </>
          )}
        </form>
      </div>
    </div>
  );
}
