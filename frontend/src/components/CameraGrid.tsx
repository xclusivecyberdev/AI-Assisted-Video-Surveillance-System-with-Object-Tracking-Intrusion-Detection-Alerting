import { useState, useEffect } from 'react';

interface Camera {
  id: string;
  name: string;
  status: string;
  is_active: boolean;
  location?: string;
}

export default function CameraGrid({ cameras }: { cameras: Camera[] }) {
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'online':
        return 'bg-green-500';
      case 'offline':
        return 'bg-gray-500';
      case 'error':
        return 'bg-red-500';
      default:
        return 'bg-yellow-500';
    }
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      {cameras.map((camera) => (
        <div
          key={camera.id}
          className="bg-gray-700 rounded-lg overflow-hidden hover:ring-2 hover:ring-blue-500 transition"
        >
          <div className="aspect-video bg-gray-800 flex items-center justify-center relative">
            <div className="text-gray-400 text-center">
              <div className="text-4xl mb-2">📹</div>
              <div>Camera Feed</div>
              <div className="text-sm">WebSocket integration required</div>
            </div>

            <div className="absolute top-2 right-2">
              <span
                className={`inline-block w-3 h-3 rounded-full ${getStatusColor(
                  camera.status
                )}`}
              />
            </div>
          </div>

          <div className="p-4">
            <h3 className="text-white font-semibold">{camera.name}</h3>
            {camera.location && (
              <p className="text-gray-400 text-sm">{camera.location}</p>
            )}
            <div className="flex justify-between items-center mt-2">
              <span
                className={`text-xs px-2 py-1 rounded ${
                  camera.is_active
                    ? 'bg-green-900 text-green-300'
                    : 'bg-gray-600 text-gray-300'
                }`}
              >
                {camera.status}
              </span>
            </div>
          </div>
        </div>
      ))}

      {cameras.length === 0 && (
        <div className="col-span-2 text-center text-gray-400 py-12">
          No cameras configured. Add cameras in the Admin Panel.
        </div>
      )}
    </div>
  );
}
