# Wallpaper Functionality Specification

## 1. Goal

Users who are already paired can create, edit, save, delete, and sync a shared wallpaper in real time.

The wallpaper flow should work like this:

1. User selects or creates a wallpaper.
2. User edits the wallpaper locally.
3. User clicks the **Save** button.
4. App uploads the final wallpaper image to **S3**.
5. Backend updates the wallpaper record in the database.
6. Backend publishes a real-time event using a **Pub/Sub model** OR **Server Side event**.
7. Partner receives the update immediately and automatically refreshes the wallpaper.

---

## 2. Main Requirements

### Functional Requirements

- Only paired users can create or update wallpapers.
- A pair can have one active shared wallpaper at a time.
- Either user in the pair can:
  - create a wallpaper
  - edit the wallpaper
  - save changes
  - delete the wallpaper
- The actual image file should be stored in **AWS S3**.
- The database should store metadata, not the raw image.
- When a wallpaper is saved, the partner should receive the update in real time.
- When a wallpaper is deleted, the partner should also receive the delete event in real time.

### Non-Functional Requirements

- Uploads should use pre-signed S3 URLs.
- Wallpaper updates should be versioned to avoid stale updates.
- Only users belonging to the pair should access that pair's wallpaper.
- Deleted wallpapers should either be soft-deleted or removed from S3 depending on product requirements.
---

## 3. Recommended Architecture

```txt
Mobile App
   |
   | 1. Request upload URL
   v
Backend API
   |
   | 2. Generate pre-signed S3 URL
   v
AWS S3

Mobile App
   |
   | 3. Upload image directly to S3
   v
AWS S3

Mobile App
   |
   | 4. Save wallpaper metadata
   v
Backend API
   |
   | 5. Update database
   | 6. Publish event
   v
Pub/Sub System / Server side event(whatever most suitable)
   |
   | 7. Real-time update
   v
Partner's App
```

---

## 4. Collections / Tables

This design assumes you already have:

- `users` collection/table
- `pairs` collection/table

Now add a `wallpapers` collection/table.

---

## 5. Users Collection Update

Each user already has a `paired` field from the pairing functionality.

Add optional wallpaper-related fields if you want fast lookup.

```ts
type User = {
  id: string;
  email: string;

  paired: boolean;
  pairId?: string;

  activeWallpaperId?: string;

  createdAt: Date;
  updatedAt: Date;
};
```

### Notes

- `pairId` should point to the pair record.
- `activeWallpaperId` can be denormalized for faster access.
- The real source of truth should still be the `wallpapers` collection.

---

## 6. Pairs Collection Update

The `pairs` collection keeps both users connected.

```ts
type Pair = {
  id: string;

  userAId: string;
  userBId: string;

  pairCode: string;

  activeWallpaperId?: string;

  createdAt: Date;
  updatedAt: Date;
};
```

### Notes

- One pair should have only one `activeWallpaperId`.
- Any wallpaper operation should validate that the requesting user belongs to this pair.

---

## 7. Wallpapers Collection

```ts
type Wallpaper = {
  id: string;

  pairId: string;

  createdBy: string;
  lastUpdatedBy: string;

  s3Bucket: string;
  s3Key: string;
  imageUrl?: string;

  thumbnailS3Key?: string;
  thumbnailUrl?: string;

  status: 'active' | 'deleted';

  version: number;

  metadata: {
    sourceType: 'gallery' | 'camera' | 'solid_color' | 'generated' | 'edited';

    width: number;
    height: number;

    backgroundColor?: string;

    editData?: WallpaperEditData;
  };

  createdAt: Date;
  updatedAt: Date;
  deletedAt?: Date;
};
```

---

## 8. Wallpaper Edit Data

The app should save the final rendered image to S3. However, storing edit data is useful if users want to reopen the wallpaper and continue editing.

```ts
type WallpaperEditData = {
  canvasWidth: number;
  canvasHeight: number;

  background: {
    type: 'image' | 'color';
    color?: string;
    imageS3Key?: string;
  };

  layers: WallpaperLayer[];
};
```

```ts
type WallpaperLayer =
  | TextLayer
  | HighlightLayer
  | DrawingLayer
  | StickerLayer;
```

### Text Layer

```ts
type TextLayer = {
  id: string;
  type: 'text';

  text: string;
  x: number;
  y: number;

  rotation: number;
  scale: number;

  color: string;
  fontSize: number;
  fontFamily: string;
  fontWeight?: 'normal' | 'bold';

  opacity: number;
  zIndex: number;
};
```

### Highlight Layer

```ts
type HighlightLayer = {
  id: string;
  type: 'highlight';

  points: Array<{
    x: number;
    y: number;
  }>;

  color: string;
  strokeWidth: number;
  opacity: number;

  zIndex: number;
};
```

### Drawing Layer

```ts
type DrawingLayer = {
  id: string;
  type: 'drawing';

  points: Array<{
    x: number;
    y: number;
  }>;

  color: string;
  strokeWidth: number;
  opacity: number;

  zIndex: number;
};
```

### Sticker Layer

```ts
type StickerLayer = {
  id: string;
  type: 'sticker';

  stickerId: string;
  stickerUrl?: string;

  x: number;
  y: number;

  rotation: number;
  scale: number;
  opacity: number;

  zIndex: number;
};
```

---

## 9. S3 File Structure

Use a deterministic and pair-scoped path.

```txt
wallpapers/{pairId}/{wallpaperId}/original.{ext}
wallpapers/{pairId}/{wallpaperId}/rendered.{ext}
wallpapers/{pairId}/{wallpaperId}/thumbnail.{ext}
```

Example:

```txt
wallpapers/pair_123/wallpaper_456/rendered.webp
```

### Recommended Format

| Use Case | Format |
|---|---|
| Best compression | WebP |
| Maximum compatibility | JPEG |
| Transparency needed | PNG |

For wallpapers, `WebP` is usually a good default.

---

## 10. API Endpoints

## 10.1 Get Current Wallpaper

```http
GET /pairs/:pairId/wallpaper
```

### Purpose

Returns the active wallpaper for a pair.

### Auth Rules

- User must be logged in.
- User must belong to the `pairId`.

### Response

```json
{
  "wallpaper": {
    "id": "wallpaper_456",
    "pairId": "pair_123",
    "imageUrl": "https://cdn.example.com/wallpapers/pair_123/wallpaper_456/rendered.webp",
    "thumbnailUrl": "https://cdn.example.com/wallpapers/pair_123/wallpaper_456/thumbnail.webp",
    "version": 4,
    "status": "active",
    "metadata": {
      "sourceType": "edited",
      "width": 1080,
      "height": 1920
    },
    "updatedAt": "2026-06-23T10:00:00.000Z"
  }
}
```

---

## 10.2 Create Upload URL

```http
POST /pairs/:pairId/wallpaper/upload-url
```

### Purpose

Creates a pre-signed S3 upload URL.

The mobile app should use this URL to upload the rendered wallpaper directly to S3.

### Request Body

```json
{
  "fileType": "image/webp",
  "fileExtension": "webp",
  "uploadType": "rendered"
}
```

### Response

```json
{
  "wallpaperId": "wallpaper_456",
  "uploadUrl": "https://s3.amazonaws.com/your-bucket/...",
  "s3Bucket": "your-bucket-name",
  "s3Key": "wallpapers/pair_123/wallpaper_456/rendered.webp",
  "expiresIn": 900
}
```

### Notes

- `expiresIn` should usually be 5 to 15 minutes.
- The backend should generate the `wallpaperId` before upload.
- Do not expose AWS secret keys to the mobile app.

---

## 10.3 Save Wallpaper

```http
POST /pairs/:pairId/wallpaper/save
```

### Purpose

Saves the uploaded wallpaper metadata after the image has already been uploaded to S3.

This is the action triggered by the **Save** button.

### Request Body

```json
{
  "wallpaperId": "wallpaper_456",
  "s3Bucket": "your-bucket-name",
  "s3Key": "wallpapers/pair_123/wallpaper_456/rendered.webp",
  "width": 1080,
  "height": 1920,
  "sourceType": "edited",
  "editData": {
    "canvasWidth": 1080,
    "canvasHeight": 1920,
    "background": {
      "type": "image",
      "imageS3Key": "wallpapers/pair_123/wallpaper_456/original.webp"
    },
    "layers": []
  },
  "clientVersion": 3
}
```

### Backend Logic

```ts
async function saveWallpaper(userId: string, pairId: string, body: SaveWallpaperDto) {
  const pair = await pairsRepo.findById(pairId);

  if (!pair) {
    throw new Error('PAIR_NOT_FOUND');
  }

  if (pair.userAId !== userId && pair.userBId !== userId) {
    throw new Error('NOT_PAIR_MEMBER');
  }

  const currentWallpaper = pair.activeWallpaperId
    ? await wallpapersRepo.findById(pair.activeWallpaperId)
    : null;

  if (currentWallpaper && body.clientVersion < currentWallpaper.version) {
    throw new Error('STALE_WALLPAPER_VERSION');
  }

  const nextVersion = currentWallpaper ? currentWallpaper.version + 1 : 1;

  const wallpaper = await wallpapersRepo.upsert({
    id: body.wallpaperId,
    pairId,
    createdBy: currentWallpaper?.createdBy ?? userId,
    lastUpdatedBy: userId,
    s3Bucket: body.s3Bucket,
    s3Key: body.s3Key,
    imageUrl: buildPublicImageUrl(body.s3Key),
    status: 'active',
    version: nextVersion,
    metadata: {
      sourceType: body.sourceType,
      width: body.width,
      height: body.height,
      editData: body.editData
    },
    updatedAt: new Date()
  });

  await pairsRepo.update(pairId, {
    activeWallpaperId: wallpaper.id,
    updatedAt: new Date()
  });

  await pubSub.publish(`pair.${pairId}.wallpaper`, {
    type: 'WALLPAPER_UPDATED',
    pairId,
    wallpaperId: wallpaper.id,
    updatedBy: userId,
    version: nextVersion,
    imageUrl: buildPublicImageUrl(body.s3Key),
    updatedAt: new Date().toISOString()
  });

  return wallpaper;
}
```

### Response

```json
{
  "success": true,
  "wallpaper": {
    "id": "wallpaper_456",
    "pairId": "pair_123",
    "imageUrl": "https://cdn.example.com/wallpapers/pair_123/wallpaper_456/rendered.webp",
    "version": 4,
    "status": "active"
  }
}
```

---

## 10.4 Delete Wallpaper

```http
DELETE /pairs/:pairId/wallpaper/:wallpaperId
```

### Purpose

Deletes or soft-deletes the active wallpaper.

### Auth Rules

- User must be logged in.
- User must belong to the pair.
- Wallpaper must belong to the same pair.

### Backend Logic

```ts
async function deleteWallpaper(userId: string, pairId: string, wallpaperId: string) {
  const pair = await pairsRepo.findById(pairId);

  if (!pair) {
    throw new Error('PAIR_NOT_FOUND');
  }

  if (pair.userAId !== userId && pair.userBId !== userId) {
    throw new Error('NOT_PAIR_MEMBER');
  }

  const wallpaper = await wallpapersRepo.findById(wallpaperId);

  if (!wallpaper || wallpaper.pairId !== pairId) {
    throw new Error('WALLPAPER_NOT_FOUND');
  }

  await wallpapersRepo.update(wallpaperId, {
    status: 'deleted',
    deletedAt: new Date(),
    lastUpdatedBy: userId,
    version: wallpaper.version + 1
  });

  await pairsRepo.update(pairId, {
    activeWallpaperId: null,
    updatedAt: new Date()
  });

  await pubSub.publish(`pair.${pairId}.wallpaper`, {
    type: 'WALLPAPER_DELETED',
    pairId,
    wallpaperId,
    deletedBy: userId,
    version: wallpaper.version + 1,
    deletedAt: new Date().toISOString()
  });

  return { success: true };
}
```

### Response

```json
{
  "success": true
}
```

---

## 11. Pub/Sub Model

You can implement pub-sub using any of these:

- Socket.IO rooms
- WebSocket channels
- Redis Pub/Sub
- Firebase Realtime Database / Firestore listeners
- AWS SNS + WebSocket API Gateway
- Ably / Pusher / Supabase Realtime

For your app, a simple and practical architecture is:

```txt
Mobile App <-> Socket.IO Gateway <-> Backend <-> Redis Pub/Sub
```

For a smaller MVP, you can start with:

```txt
Mobile App <-> Socket.IO Server
```

---

## 12. Pub/Sub Channels

Each pair should have a private channel.

```txt
pair.{pairId}.wallpaper
```

Example:

```txt
pair.pair_123.wallpaper
```

Only the two users in that pair should be allowed to subscribe to this channel.

---

## 13. Socket.IO Room Design

When a user connects to Socket.IO:

1. User sends auth token.
2. Backend verifies token.
3. Backend finds user's `pairId`.
4. Backend joins the user to a room.

```txt
room: pair:{pairId}
```

Example:

```txt
pair:pair_123
```

---

## 14. Socket Events

## 14.1 Client Connects

```ts
socket.on('connect', () => {
  socket.emit('pair:join', {
    pairId: 'pair_123'
  });
});
```

### Backend Validation

```ts
socket.on('pair:join', async ({ pairId }) => {
  const userId = socket.user.id;

  const pair = await pairsRepo.findById(pairId);

  if (!pair || (pair.userAId !== userId && pair.userBId !== userId)) {
    socket.emit('error', {
      code: 'NOT_PAIR_MEMBER'
    });
    return;
  }

  socket.join(`pair:${pairId}`);
});
```

---

## 14.2 Wallpaper Updated Event

Server emits this when a wallpaper is saved.

```ts
io.to(`pair:${pairId}`).emit('wallpaper:updated', {
  type: 'WALLPAPER_UPDATED',
  pairId: 'pair_123',
  wallpaperId: 'wallpaper_456',
  imageUrl: 'https://cdn.example.com/wallpapers/pair_123/wallpaper_456/rendered.webp',
  version: 4,
  updatedBy: 'user_111',
  updatedAt: '2026-06-23T10:00:00.000Z'
});
```

### Client Handling

```ts
socket.on('wallpaper:updated', (event) => {
  if (event.updatedBy === currentUser.id) {
    return;
  }

  updateWallpaperPreview(event.imageUrl);
  setWallpaperVersion(event.version);
});
```

---

## 14.3 Wallpaper Deleted Event

Server emits this when a wallpaper is deleted.

```ts
io.to(`pair:${pairId}`).emit('wallpaper:deleted', {
  type: 'WALLPAPER_DELETED',
  pairId: 'pair_123',
  wallpaperId: 'wallpaper_456',
  version: 5,
  deletedBy: 'user_111',
  deletedAt: '2026-06-23T10:05:00.000Z'
});
```

### Client Handling

```ts
socket.on('wallpaper:deleted', (event) => {
  if (event.deletedBy === currentUser.id) {
    return;
  }

  clearWallpaperPreview();
  setWallpaperVersion(event.version);
});
```

---

## 15. Save Flow

```txt
User edits wallpaper locally
        |
        v
User clicks Save
        |
        v
App renders final image from canvas/editor
        |
        v
App requests pre-signed S3 upload URL from backend
        |
        v
Backend validates pair access
        |
        v
Backend returns pre-signed upload URL
        |
        v
App uploads rendered image to S3
        |
        v
App calls Save Wallpaper API with S3 key and editData
        |
        v
Backend updates wallpapers collection
        |
        v
Backend updates pair.activeWallpaperId
        |
        v
Backend publishes wallpaper updated event
        |
        v
Partner receives real-time update
        |
        v
Partner app refreshes wallpaper UI
```

---

## 16. Delete Flow

```txt
User clicks Delete Wallpaper
        |
        v
App calls Delete Wallpaper API
        |
        v
Backend validates pair access
        |
        v
Backend soft-deletes wallpaper
        |
        v
Backend clears pair.activeWallpaperId
        |
        v
Backend publishes wallpaper deleted event
        |
        v
Partner receives real-time delete update
        |
        v
Partner app removes wallpaper from UI
```

---

## 17. Important Versioning Rule

Every wallpaper should have a `version` number.

Example:

```txt
version 1 -> first wallpaper created
version 2 -> user A edits and saves
version 3 -> user B edits and saves
version 4 -> user A deletes wallpaper
```

This prevents stale saves.

### Example Conflict

1. User A opens wallpaper version `3`.
2. User B saves version `4`.
3. User A tries to save using old version `3`.
4. Backend should reject or force conflict resolution.

Recommended response:

```json
{
  "error": {
    "code": "STALE_WALLPAPER_VERSION",
    "message": "Wallpaper has already been updated by your partner. Please reload before saving."
  }
}
```

---

## 18. S3 Upload Security

### Do This

- Generate pre-signed upload URLs only from the backend.
- Keep S3 bucket private.
- Use CloudFront or signed URLs for reading private images.
- Validate file type before generating upload URL.
- Limit upload file size.
- Store files under `wallpapers/{pairId}/{wallpaperId}/`.

### Avoid This

- Do not upload through your backend unless necessary.
- Do not expose AWS credentials in the app.
- Do not make the whole bucket public.
- Do not trust file extension only.

---

## 19. Suggested S3 Upload Limits

| Field | Recommended Value |
|---|---:|
| Max image size | 10 MB |
| Upload URL expiry | 5-15 minutes |
| Rendered image width | 1080 px or device width |
| Rendered image height | 1920 px or device height |
| Thumbnail width | 300-500 px |

---

## 20. Backend Validation Checklist

Before creating upload URL:

- User is authenticated.
- User has `paired = true`.
- User has `pairId`.
- Pair exists.
- User belongs to the pair.
- File type is allowed.
- File size is within limit.

Before saving wallpaper:

- User is authenticated.
- User belongs to pair.
- S3 key belongs to the same pair path.
- S3 object exists.
- Version is not stale.
- Metadata is valid.

Before deleting wallpaper:

- User is authenticated.
- User belongs to pair.
- Wallpaper exists.
- Wallpaper belongs to same pair.
- Wallpaper is active.

---

## 21. Recommended Database Indexes

### Wallpapers

```txt
pairId + status
pairId + updatedAt
createdBy + createdAt
lastUpdatedBy + updatedAt
```

### Pairs

```txt
userAId
userBId
activeWallpaperId
```

---

## 22. Error Codes

| Code | Meaning |
|---|---|
| `UNAUTHENTICATED` | User is not logged in |
| `PAIR_NOT_FOUND` | Pair does not exist |
| `NOT_PAIRED` | User is not paired yet |
| `NOT_PAIR_MEMBER` | User does not belong to this pair |
| `INVALID_FILE_TYPE` | Uploaded file type is not allowed |
| `FILE_TOO_LARGE` | Uploaded image is too large |
| `UPLOAD_NOT_FOUND` | S3 object was not found after upload |
| `WALLPAPER_NOT_FOUND` | Wallpaper does not exist |
| `WALLPAPER_ALREADY_DELETED` | Wallpaper is already deleted |
| `STALE_WALLPAPER_VERSION` | User is trying to save an old version |
| `PUBSUB_FAILED` | Update saved but real-time event failed |

---

## 23. Recommended MVP Approach

For your first version, keep it simple:

1. Use one active wallpaper per pair.
2. Let users edit locally.
3. Upload only when user clicks **Save**.
4. Store final rendered image in S3.
5. Store edit layers in the database.
6. Use Socket.IO rooms for real-time updates.
7. Add version numbers to avoid stale saves.

Recommended stack:

```txt
Mobile App: React Native / Expo
Backend: Node.js / NestJS or Express
Database: PostgreSQL / MongoDB / Firestore
Storage: AWS S3
Realtime: Socket.IO
Pub/Sub Scale Layer: Redis Pub/Sub
CDN: CloudFront
```

---

## 24. Future Improvements

Later, you can add:

- Multiple wallpaper history
- Undo / redo
- Live cursor updates
- Real-time collaborative drawing
- Partner typing/editing indicators
- Wallpaper reactions
- Scheduled wallpapers
- Android home screen widget support
- iOS widget support
- CloudFront signed URLs
- Image moderation
- Automatic image compression
- Background upload retries

---

## 25. Key Design Decision

For the current version, do **not** sync every editing action in real time.

Only sync after the user clicks **Save**.

This makes the system simpler, cheaper, and more reliable.

### Current MVP Behavior

```txt
Edit locally -> Save -> Upload to S3 -> Update DB -> Pub/Sub event -> Partner sees update
```

### Later Advanced Behavior

```txt
Every stroke/text movement/layer update -> Pub/Sub event -> Partner sees live editing
```

Start with the MVP behavior first.
