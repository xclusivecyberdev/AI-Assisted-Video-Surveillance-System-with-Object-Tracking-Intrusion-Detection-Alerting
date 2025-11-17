export default function StatsCards({ stats }: { stats: any }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      <div className="bg-gray-800 rounded-lg p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-gray-400 text-sm">Total Cameras</p>
            <p className="text-3xl font-bold text-white mt-1">
              {stats.cameras.total}
            </p>
          </div>
          <div className="text-4xl">📹</div>
        </div>
        <div className="mt-4 flex gap-4 text-sm">
          <span className="text-green-400">
            {stats.cameras.active} active
          </span>
          <span className="text-gray-400">
            {stats.cameras.offline} offline
          </span>
        </div>
      </div>

      <div className="bg-gray-800 rounded-lg p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-gray-400 text-sm">Events Today</p>
            <p className="text-3xl font-bold text-white mt-1">
              {stats.events.today}
            </p>
          </div>
          <div className="text-4xl">🔔</div>
        </div>
        <div className="mt-4 text-sm text-gray-400">
          {stats.events.this_week} this week
        </div>
      </div>

      <div className="bg-gray-800 rounded-lg p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-gray-400 text-sm">Unacknowledged</p>
            <p className="text-3xl font-bold text-orange-400 mt-1">
              {stats.events.unacknowledged}
            </p>
          </div>
          <div className="text-4xl">⚠️</div>
        </div>
        <div className="mt-4 text-sm text-gray-400">
          Requires attention
        </div>
      </div>

      <div className="bg-gray-800 rounded-lg p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-gray-400 text-sm">Critical Today</p>
            <p className="text-3xl font-bold text-red-400 mt-1">
              {stats.events.critical_today}
            </p>
          </div>
          <div className="text-4xl">🚨</div>
        </div>
        <div className="mt-4 text-sm text-gray-400">
          High severity events
        </div>
      </div>
    </div>
  );
}
