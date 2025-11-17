import { formatDistanceToNow } from 'date-fns';
import { eventApi } from '../lib/api';

interface Event {
  id: string;
  event_type: string;
  severity: string;
  description: string;
  created_at: string;
  camera_id: string;
  is_acknowledged: boolean;
}

export default function EventList({
  events,
  onEventUpdate,
}: {
  events: Event[];
  onEventUpdate: () => void;
}) {
  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical':
        return 'bg-red-600';
      case 'high':
        return 'bg-orange-600';
      case 'medium':
        return 'bg-yellow-600';
      case 'low':
        return 'bg-blue-600';
      default:
        return 'bg-gray-600';
    }
  };

  const handleAcknowledge = async (eventId: string) => {
    try {
      await eventApi.update(eventId, { is_acknowledged: true });
      onEventUpdate();
    } catch (error) {
      console.error('Error acknowledging event:', error);
    }
  };

  return (
    <div className="space-y-3 max-h-[600px] overflow-y-auto">
      {events.map((event) => (
        <div
          key={event.id}
          className="bg-gray-700 rounded-lg p-4 hover:bg-gray-600 transition"
        >
          <div className="flex justify-between items-start mb-2">
            <span
              className={`text-xs px-2 py-1 rounded text-white ${getSeverityColor(
                event.severity
              )}`}
            >
              {event.severity.toUpperCase()}
            </span>
            <span className="text-xs text-gray-400">
              {formatDistanceToNow(new Date(event.created_at), {
                addSuffix: true,
              })}
            </span>
          </div>

          <h4 className="text-white font-medium mb-1">
            {event.event_type.replace(/_/g, ' ').toUpperCase()}
          </h4>
          <p className="text-gray-300 text-sm mb-2">{event.description}</p>

          <div className="flex justify-between items-center">
            <span className="text-xs text-gray-400">
              Camera: {event.camera_id.substring(0, 8)}
            </span>
            {!event.is_acknowledged && (
              <button
                onClick={() => handleAcknowledge(event.id)}
                className="text-xs px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700"
              >
                Acknowledge
              </button>
            )}
          </div>
        </div>
      ))}

      {events.length === 0 && (
        <div className="text-center text-gray-400 py-8">
          No recent alerts
        </div>
      )}
    </div>
  );
}
