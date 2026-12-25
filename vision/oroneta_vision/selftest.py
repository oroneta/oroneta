"""Does the model see on this processor the same as when it was packed? A drawing of a sailing boat, always the same."""
import cv2
import numpy as np


def drawing():
    im = np.full((360, 640, 3), (230, 205, 170), np.uint8)
    im[210:] = (140, 100, 50)
    for points, colour in (([(180, 200), (460, 200), (425, 250), (215, 250)], 250), ([(328, 50), (328, 190), (440, 190)], 245), ([(312, 60), (312, 190), (220, 190)], 235)):
        cv2.fillPoly(im, [np.array(points)], (colour,) * 3)
    cv2.line(im, (320, 200), (320, 40), (60, 60, 60), 5)
    return im


def answer(model) -> dict:
    """What the model is most sure of in the drawing. It does not have to be right: it has to be always the same."""
    labels, boxes, scores = model.raw(drawing(), 0.0)
    i = int(np.argmax(scores))
    return {"label": int(labels[i]), "box": [round(float(v), 1) for v in boxes[i]], "score": round(float(scores[i]), 3)}


def differs(got, wanted) -> str | None:
    """Small differences are normal between processors. None if it is the same."""
    if got["label"] != wanted["label"] or not abs(got["score"] - wanted["score"]) <= 0.1 or not np.allclose(got["box"], wanted["box"], atol=10):
        return f"in the drawing it sees {got}, and it should see {wanted}"
