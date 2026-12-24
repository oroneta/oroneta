# Privacy

The cameras of Oroneta see people who have not asked to be seen. These are the rules of this part of the product.

## What it never does

- No face recognition, and no other way of knowing who a person is: no gait, no clothes, no comparison with a list.
- No guess about age, sex, origin, mood or intention. The only class is `person`.
- It does not follow a person from one camera to another. The number of a track lasts while the object is in view, and it is never written.
- No drone acts on a person by itself. An alert is a proposal, and a person decides.

There is no code or model for any of this in `vision/`. Adding it is not a setting: it needs a new decision, in writing.

## What it stores

| | By default | Can be changed |
|---|---|---|
| Video | Nothing | No option exists |
| One picture per alert | **Off** | `--evidence DIR` turns it on |
| People in that picture | Hidden with a mosaic | `--show-people` shows them. Only with a written reason |
| Time it is kept | 7 days, then deleted | `--keep-days` |
| Alert | Class, place, time, confidence. Nothing about who | |

To hide more people, the mosaic starts at a lower score (0.2) than an alert (0.5). If there is no person detector, no picture is stored.

## What it does not guarantee

- **Hidden is not anonymous.** The detector misses people, above all small, partly covered or at night. Those stay visible. Clothes, place and time can also identify somebody.
- Number plates and names of vessels are not hidden.
- Deletion happens when the program starts and when it stores a picture. If the program is stopped, nothing is deleted. Copies made by others are not deleted.
- The pictures are not encrypted here. The disk must be, and the folder must have few readers.
- `--annotate` writes every frame with people visible. It is for tests only.
- The video that Mirador (the control panel) shows is another part of the product, and these rules do not cover it.

## Before switching it on at a site

In the EU a picture of a person is personal data (GDPR), even without recognition. The customer decides why the cameras are there, so the customer normally answers for them. With a data protection adviser:

1. Impact assessment. Systematic watching of a public area usually needs one.
2. Signs at the entrances, and a contact for people who ask for their data.
3. Decide `--keep-days`. National law may set a maximum: for Spain, check the one month of article 22 of Organic Law 3/2018.
4. Keep streets, homes and places of rest out of view, or mask them. **There is no mask for zones yet.**
5. Tell the workers and their representatives.
