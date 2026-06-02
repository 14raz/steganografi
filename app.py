from flask import Flask, render_template, request, redirect
import os
import sqlite3
import base64
import uuid
import qrcode

from PIL import Image, ImageDraw

app = Flask(__name__)

DB = "database.db"

os.makedirs("static/signatures", exist_ok=True)
os.makedirs("static/qr", exist_ok=True)


def init_db():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id TEXT PRIMARY KEY,
        signature TEXT,
        qr TEXT
    )
    """)

    conn.commit()
    conn.close()


init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/save", methods=["POST"])
def save():

    user_id = request.form["user_id"]
    signature = request.form["signature"]

    center_image = request.files.get("center_image")

    sign_name = f"{uuid.uuid4()}.png"
    sign_path = os.path.join(
        "static/signatures",
        sign_name
    )

    signature = request.form.get("signature")

    print("SIGNATURE =", signature)
    if not signature:
        return "Tanda tangan tidak terkirim dari form"

    img_data = signature.split(",")[1]

    with open(sign_path, "wb") as f:
        f.write(base64.b64decode(img_data))

    profile_url = request.host_url + "profile/" + user_id

    qr = qrcode.QRCode(
        version=4,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4
    )

    qr.add_data(profile_url)
    qr.make(fit=True)

    qr_img = qr.make_image(
        fill_color="black",
        back_color="white"
    ).convert("RGB")

    if center_image:

        logo = Image.open(center_image)

        logo = logo.convert("RGB")

        logo.thumbnail((120,120))

        mask = Image.new(
            "L",
            (120,120),
            0
        )

        draw = ImageDraw.Draw(mask)

        draw.ellipse(
            (0,0,120,120),
            fill=255
        )

        logo = logo.resize((120,120))

        x = (qr_img.width-120)//2
        y = (qr_img.height-120)//2

        white_bg = Image.new(
            "RGB",
            (140,140),
            "white"
        )

        qr_img.paste(
            white_bg,
            (x-10,y-10)
        )

        qr_img.paste(
            logo,
            (x,y),
            mask
        )

    qr_name = f"{user_id}.png"

    qr_path = os.path.join(
        "static/qr",
        qr_name
    )

    qr_img.save(qr_path)

    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
    INSERT OR REPLACE INTO users
    VALUES(?,?,?)
    """,(
        user_id,
        sign_name,
        qr_name
    ))

    conn.commit()
    conn.close()

    return redirect(
        "/profile/" + user_id
    )


@app.route("/profile/<user_id>")
def profile(user_id):

    conn = sqlite3.connect(DB)

    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM users WHERE id=?",
        (user_id,)
    )

    user = cur.fetchone()

    conn.close()

    return render_template(
        "profile.html",
        user=user
    )


if __name__ == "__main__":
    app.run(debug=True)