# MongoDB Collections

MongoDB uses application-managed collection setup rather than Alembic revisions. The runtime document serialization and index definitions live in `app/db/collections.py`, `app/db/mongo.py`, and `app/repositories/mongo_device_repository.py`.

Set these values in `.env` before starting the API:

```dotenv
REPOSITORY_BACKEND=mongo
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=netpulse_db
DEVICES_COLLECTION=devices
ALERTS_COLLECTION=alerts
```

On startup, the application creates a unique ascending index on `devices.device_id` and a compound ascending index on `alerts.device_id` and `alerts.timestamp`. Repeating index initialization is safe. Verify the setup with `mongosh`:

```javascript
use netpulse_db
show collections
db.devices.getIndexes()
db.alerts.getIndexes()
```

The device document contains `device_id`, `name`, `device_type`, `ip_address`, `status`, and optional `location`. IP addresses are stored as strings. Older documents without `location` are read as `location: null`; new writes include the field when supplied. Alert documents contain `device_id`, `message`, and a BSON `timestamp`.

For API verification, start the app with MongoDB available, register a device in `/docs`, change it from online to offline twice, and confirm `GET /alerts` contains one alert. Restart the API and confirm the device and alert remain present.
