# Pairing Functionality Specification

## 1. Goal

The app allows two users to pair with each other using a unique pairing code.

Each user has one unique code. Another user can enter that code to become their partner. Once paired, both users are marked as paired and cannot pair with anyone else.

A separate `pairs` collection stores the relationship between the two users.

---

## 2. Main Rules

1. Every user has a unique pairing code.
2. No two users can have the same pairing code.
3. A user can only have one partner.
4. A user cannot pair with themselves.
5. A user cannot pair if they are already paired.
6. A user cannot pair with another user who is already paired.
7. When two users are paired:
   - A new document is created in the `pairs` collection.
   - Both users get `paired: true` in the `users` collection.
   - Both users store the `pairId` for easy lookup.
8. Pairing should happen inside a database transaction to avoid race conditions.

---

## 3. Collections

## 3.1 Users Collection

Collection name:

```txt
users
```

Each document ID should be the authenticated user's UID.

Example document:

```json
{
  "uid": "user_123",
  "email": "user@example.com",
  "emailVerified": true,
  "displayName": "Puneet",
  "pairCode": "A8K92L",
  "paired": false,
  "pairId": null,
  "createdAt": "server_timestamp",
  "updatedAt": "server_timestamp"
}
```

### Fields

| Field | Type | Required | Description |
|---|---:|---:|---|
| `uid` | string | Yes | User's auth UID. |
| `email` | string | Yes | User email. |
| `emailVerified` | boolean | Yes | Whether the email is verified. |
| `displayName` | string | No | User's display name. |
| `pairCode` | string | Yes | Unique code generated for this user. |
| `paired` | boolean | Yes | Whether the user is already paired. |
| `pairId` | string or null | Yes | ID of the pair document if paired. |
| `createdAt` | timestamp | Yes | User document creation time. |
| `updatedAt` | timestamp | Yes | Last update time. |

---

## 3.2 Pairs Collection

Collection name:

```txt
pairs
```

Each document represents one couple / pair.

Example document:

```json
{
  "pairId": "pair_abc123",
  "userAId": "user_123",
  "userBId": "user_456",
  "userACode": "A8K92L",
  "userBCode": "M4Z19Q",
  "status": "active",
  "createdAt": "server_timestamp",
  "updatedAt": "server_timestamp"
}
```

### Fields

| Field | Type | Required | Description |
|---|---:|---:|---|
| `pairId` | string | Yes | Unique ID of the pair document. |
| `userAId` | string | Yes | User who owns the code that was entered. |
| `userBId` | string | Yes | User who entered the code. |
| `userACode` | string | Yes | Pairing code of user A. |
| `userBCode` | string | Yes | Pairing code of user B. |
| `status` | string | Yes | Usually `active`. Can later support `removed`, `blocked`, etc. |
| `createdAt` | timestamp | Yes | Pair creation time. |
| `updatedAt` | timestamp | Yes | Last update time. |

---

## 4. Pair Code Generation

Each user gets a randomly generated unique code.

Example format:

```txt
A8K92L
```

Recommended format:

- 6 to 8 characters.
- Uppercase letters and numbers.
- Avoid confusing characters like `O`, `0`, `I`, and `1`.

Recommended character set:

```txt
ABCDEFGHJKLMNPQRSTUVWXYZ23456789
```

---

## 5. Code Generation Logic

When a user signs up and verifies their email:

1. Generate a random code.
2. Check if the code already exists in the `users` collection.
3. If it exists, generate another code.
4. Repeat until a unique code is found.
5. Save the code in the user's document.

Pseudo-code:

```ts
async function generateUniquePairCode(): Promise<string> {
  const chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  const length = 6;

  while (true) {
    let code = "";

    for (let i = 0; i < length; i++) {
      code += chars[Math.floor(Math.random() * chars.length)];
    }

    const existingUser = await db
      .collection("users")
      .where("pairCode", "==", code)
      .limit(1)
      .get();

    if (existingUser.empty) {
      return code;
    }
  }
}
```

---

## 6. Pairing Flow

## 6.1 User A Shares Code

User A opens the app and sees their pairing code.

Example:

```txt
A8K92L
```

User A shares this code with User B.

---

## 6.2 User B Enters Code

User B enters User A's code in the app.

The backend then performs these checks:

1. Check that User B is logged in.
2. Check that User B's email is verified.
3. Find User A by `pairCode`.
4. Check that User A exists.
5. Check that User A is not User B.
6. Check that User A is not already paired.
7. Check that User B is not already paired.
8. Create a new document in `pairs`.
9. Update both user documents:
   - `paired: true`
   - `pairId: newlyCreatedPairId`
10. Return success.

---

## 7. Important Transaction Requirement

Pairing must be done inside a transaction.

Reason:

Two users may try to enter the same code at the same time. Without a transaction, both requests could pass the checks and create invalid duplicate pairs.

The transaction ensures only one pairing succeeds.

---

## 8. Pairing Pseudo-Code

```ts
async function pairWithCode(currentUserId: string, enteredCode: string) {
  if (!enteredCode || enteredCode.trim().length === 0) {
    throw new Error("Pair code is required.");
  }

  const normalizedCode = enteredCode.trim().toUpperCase();

  await db.runTransaction(async (transaction) => {
    const currentUserRef = db.collection("users").doc(currentUserId);
    const currentUserSnap = await transaction.get(currentUserRef);

    if (!currentUserSnap.exists) {
      throw new Error("Current user does not exist.");
    }

    const currentUser = currentUserSnap.data();

    if (!currentUser.emailVerified) {
      throw new Error("Please verify your email before pairing.");
    }

    if (currentUser.paired === true) {
      throw new Error("You are already paired with someone.");
    }

    const targetUserQuery = await db
      .collection("users")
      .where("pairCode", "==", normalizedCode)
      .limit(1)
      .get();

    if (targetUserQuery.empty) {
      throw new Error("Invalid pair code.");
    }

    const targetUserDoc = targetUserQuery.docs[0];
    const targetUserRef = targetUserDoc.ref;
    const targetUser = targetUserDoc.data();

    if (targetUser.uid === currentUserId) {
      throw new Error("You cannot pair with yourself.");
    }

    if (targetUser.paired === true) {
      throw new Error("This user is already paired with someone else.");
    }

    const pairRef = db.collection("pairs").doc();

    const pairData = {
      pairId: pairRef.id,
      userAId: targetUser.uid,
      userBId: currentUserId,
      userACode: targetUser.pairCode,
      userBCode: currentUser.pairCode,
      status: "active",
      createdAt: serverTimestamp(),
      updatedAt: serverTimestamp()
    };

    transaction.set(pairRef, pairData);

    transaction.update(targetUserRef, {
      paired: true,
      pairId: pairRef.id,
      updatedAt: serverTimestamp()
    });

    transaction.update(currentUserRef, {
      paired: true,
      pairId: pairRef.id,
      updatedAt: serverTimestamp()
    });
  });

  return {
    success: true,
    message: "Pairing successful."
  };
}
```

---

## 9. Recommended Backend API Endpoints

## 9.1 Create User Profile

```http
POST /users/create-profile
```

Creates the user document after sign-up and email verification.

### Request

```json
{
  "uid": "user_123",
  "email": "user@example.com",
  "displayName": "Puneet"
}
```

### Backend Logic

1. Verify auth token.
2. Check email verification.
3. Generate unique pair code.
4. Create user document.

### Response

```json
{
  "success": true,
  "user": {
    "uid": "user_123",
    "pairCode": "A8K92L",
    "paired": false,
    "pairId": null
  }
}
```

---

## 9.2 Pair With Code

```http
POST /pairs/create
```

Pairs the current user with another user using a pair code.

### Request

```json
{
  "code": "A8K92L"
}
```

### Backend Logic

1. Verify auth token.
2. Check current user exists.
3. Check current user is not already paired.
4. Find target user by code.
5. Check target user exists.
6. Check target user is not current user.
7. Check target user is not already paired.
8. Create pair document.
9. Update both users.

### Response

```json
{
  "success": true,
  "pairId": "pair_abc123",
  "message": "Pairing successful."
}
```

---

## 10. Error Responses

| Case | Error Message |
|---|---|
| Code is empty | `Pair code is required.` |
| Code does not exist | `Invalid pair code.` |
| User enters own code | `You cannot pair with yourself.` |
| Current user is already paired | `You are already paired with someone.` |
| Target user is already paired | `This user is already paired with someone else.` |
| Email is not verified | `Please verify your email before pairing.` |
| User document does not exist | `User profile not found.` |

---

## 11. Database Indexes

For efficient lookup, add an index on:

```txt
users.pairCode
```

Also enforce uniqueness at application level.

If your database supports unique constraints, enforce uniqueness at the database level too.

---

## 12. Firestore Security Rules Concept

Client apps should not directly update pairing fields like `paired` and `pairId`.

Recommended approach:

- Client can read its own user document.
- Client can read its own pair document.
- Client cannot directly set `paired` or `pairId`.
- Pair creation should happen through backend/cloud function only.

Conceptual rule:

```js
match /users/{userId} {
  allow read: if request.auth != null && request.auth.uid == userId;

  allow update: if request.auth != null
    && request.auth.uid == userId
    && !request.resource.data.diff(resource.data).affectedKeys()
      .hasAny(["paired", "pairId", "pairCode"]);
}

match /pairs/{pairId} {
  allow read: if request.auth != null
    && request.auth.uid in [resource.data.userAId, resource.data.userBId];

  allow write: if false;
}
```

Pair creation should be handled by a trusted backend function.

---

## 13. Recommended Firebase Cloud Function Structure

```txt
functions/
  src/
    users/
      createUserProfile.ts
    pairs/
      createPair.ts
    utils/
      generatePairCode.ts
      errors.ts
```

---

## 14. Future Extension Support

The `pairs` collection can later be connected to features like:

1. Shared wallpapers.
2. Collaborative image editing.
3. Shared notes.
4. Couple widgets.
5. Partner status.
6. Notifications.
7. Pair removal.
8. Blocking or reporting.

Possible future pair document:

```json
{
  "pairId": "pair_abc123",
  "userAId": "user_123",
  "userBId": "user_456",
  "status": "active",
  "activeWallpaperId": "wallpaper_789",
  "lastInteractionAt": "server_timestamp",
  "createdAt": "server_timestamp",
  "updatedAt": "server_timestamp"
}
```

---

## 15. Recommended Final Data Model

## users/{uid}

```json
{
  "uid": "string",
  "email": "string",
  "emailVerified": true,
  "displayName": "string",
  "pairCode": "string",
  "paired": false,
  "pairId": null,
  "createdAt": "timestamp",
  "updatedAt": "timestamp"
}
```

## pairs/{pairId}

```json
{
  "pairId": "string",
  "userAId": "string",
  "userBId": "string",
  "userACode": "string",
  "userBCode": "string",
  "status": "active",
  "createdAt": "timestamp",
  "updatedAt": "timestamp"
}
```

---

## 16. Summary

This pairing system uses a simple code-based flow:

1. User signs up and verifies email.
2. Backend generates a unique pair code.
3. Another user enters that code.
4. Backend validates both users.
5. Backend creates a pair document.
6. Backend updates both users with `paired: true` and the same `pairId`.
7. Both users are now locked to one partner.

This structure is simple, safe, and ready for future collaborative features.
