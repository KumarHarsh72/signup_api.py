from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import random, os 
import mysql.connector
from pydantic import BaseModel
import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://bitlx.onrender.com"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
class signup(BaseModel):
    email:str

class verify_otp_signup(BaseModel):
    email: str
    h_number: str
    r_number: str
    p_number: str
    password: str
    name: str
    otp: str

@app.get("/")
def working():
    return{"message":"your api is working"}

@app.post("/signup")
def signUp(request:signup):

    email = request.email

    db = None
    cursor = None
    try:
        if email.endswith("@bitmesra.ac.in"):
            db = mysql.connector.connect(
            host=os.environ.get("DB_HOST"),
            user=os.environ.get("DB_USER"),
            password=os.environ.get("DB_PASSWORD"),
            database=os.environ.get("DB_DATABASE"),
            port=int(os.environ.get("DB_PORT"))
            )

            cursor = db.cursor()

            cursor.execute("""
                DELETE FROM email_otp_signup
                where email = %s
            """,(email,))

            cursor.execute("""
                select email from users
                where email = %s
            """,(email,))
            user=cursor.fetchone()

            if not user:
                cursor.execute("""
                    select email from email_otp_signup
                    where email = %s
            """,(email,))
                exist=cursor.fetchone()

                if not exist:
                    configuration = sib_api_v3_sdk.Configuration()
                    configuration.api_key['api-key'] = os.environ.get("BREVO_API_KEY")
        
                    api_instance = sib_api_v3_sdk.TransactionalEmailsApi(
                    sib_api_v3_sdk.ApiClient(configuration)
                    )
        
                    otp=random.randint(1000,9999)

                    send_email = sib_api_v3_sdk.SendSmtpEmail(
                        to=[{"email": email}],
                        sender={"email": "bitlx4@gmail.com", "name":    "Bit-LX"},
                        subject="Your OTP for SIGNUP",
                        html_content=f"""
                        <h3>Your OTP is:</h3>
                        <h1>{otp}</h1>
                        <p>This OTP will expire in 5 minutes.</p>
                        """
                    )

                    try:
                        api_instance.send_transac_email(send_email)
                        cursor.execute("""
                        INSERT INTO email_otp_signup (email, otp, expires_at)
                        VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL 5 MINUTE))
                        """, (email, otp))
                        db.commit()
                        return{"message":"otp send succesfully"}
            
                    except ApiException as e:
                        return{"message":"otp not send ", "error":str(e)}
                else:
                    return{"message":"otp is already sent please try again after 5 minute..."}
            else:
                return{"message":"user exist"}
        else:
            return{"message":"the email should end with @bitmesra.ac.in"}
    except mysql.connector.Error as err:
        return {"message": "Database connection failed", "error": str(err)}
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()

@app.post("/verify_otp_signup")
def verify_otp(request:verify_otp_signup):

    otp = request.otp
    email = request.email
    h_number = request.h_number
    r_number = request.r_number
    p_number = request.p_number
    password = request.password
    name = request.name

    db = None
    cursor = None
    
    try:
        db = mysql.connector.connect(
        host=os.environ.get("DB_HOST"),
        user=os.environ.get("DB_USER"),
        password=os.environ.get("DB_PASSWORD"),
        database=os.environ.get("DB_DATABASE"),
        port=int(os.environ.get("DB_PORT"))
        )

        cursor = db.cursor()
    
        cursor.execute("""
            delete from email_otp_signup
            where expires_at < NOW()
        """)
        db.commit()

        cursor.execute("""
            select otp from email_otp_signup
            where email=%s and otp=%s
        """,(email, otp))
        exist = cursor.fetchone()

        if exist:
            # 1. Clear verification data
            cursor.execute("DELETE FROM email_otp_signup WHERE email = %s", (email,))
            
            # 2. Insert persistent profile user info
            cursor.execute("""
                INSERT INTO users(email, h_number, r_number, p_number, pass, name, credits)
                VALUES(%s, %s, %s, %s, %s, %s, %s)
            """, (email, h_number, r_number, p_number, password, name, 0))
            db.commit() # Commit right away!

            try:
                configuration = sib_api_v3_sdk.Configuration()
                configuration.api_key['api-key'] = os.environ.get("BREVO_API_KEY")
                api_instance = sib_api_v3_sdk.TransactionalEmailsApi(sib_api_v3_sdk.ApiClient(configuration))

                welcome_html_content = f"""
                    <!DOCTYPE html>
                    <html>
                    <head>
                        <meta charset="utf-8">
                        <title>Welcome to BitLX</title>
                        <style>
                            body {{
                                font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
                                background-color: #f4f6f9;
                                margin: 0;
                                padding: 0;
                                color: #333333;
                            }}
                            .email-container {{
                                max-width: 600px;
                                margin: 20px auto;
                                background: #ffffff;
                                border-radius: 8px;
                                overflow: hidden;
                                box-shadow: 0 4px 15px rgba(0,0,0,0.05);
                                border: 1px solid #e1e4e8;
                            }}
                            .header {{
                                background-color: #0d1117;
                                padding: 25px 30px;
                                text-align: center;
                            }}                
                            .header h1 {{
                                color: #ffffff;
                                margin: 0;
                                font-size: 24px;
                                letter-spacing: 2px;
                                font-weight: 600;
                            }}
                            .header span {{
                                color: #e67e22;
                            }}
                            .content {{
                                padding: 30px;
                            }}
                            .welcome-text {{
                                font-size: 18px;
                                font-weight: 600;
                                color: #1a202c;
                                margin-bottom: 20px;
                            }}
                            .credential-box {{
                                background-color: #f8f9fa;
                                border-left: 4px solid #0d1117;
                                padding: 20px;
                                margin: 25px 0;
                                border-radius: 0 6px 6px 0;
                            }}
                            .credential-row {{
                                padding: 8px 0;
                                border-bottom: 1px solid #edf2f7;
                                clear: both;
                                overflow: hidden;
                            }}
                            .credential-row:last-child {{
                                border-bottom: none;
                            }}
                            .label {{
                                font-weight: bold;
                                color: #4a5568;
                                float: left;
                                width: 150px;
                            }}
                            .value {{
                                color: #2d3748;
                                font-family: 'Courier New', Courier, monospace;
                                float: left;
                            }}
                            .caution-box {{
                                background-color: #fffaf0;
                                border: 1px solid #feebc8;
                                border-left: 4px solid #dd6b20;
                                padding: 20px;
                                border-radius: 6px;
                                margin-top: 30px;
                            }}
                            .caution-title {{
                                color: #dd6b20;
                                font-weight: bold;
                                margin-bottom: 8px;
                                font-size: 15px;
                            }}
                            .footer {{
                                background-color: #f7fafc;
                                padding: 20px;
                                text-align: center;
                                font-size: 12px;
                                color: #a0aec0;
                                border-top: 1px solid #edf2f7;
                            }}
                            .brand-logo{{
                                height: 50px;
                                width: auto;
                                margin-bottom: 8px;
                                display: inline-block;
                            }}
                        </style>
                    </head>
                    <body>
                        <div class="email-container">
                            <div class="header">
                                <img class="brand-logo" src="https://drive.google.com/file/d/1Q34AqMxREa3enlxDK6FnAVaaWafYLTUQ/view?usp=drive_link" alt="BitLX Logo">
                                <h1>BIT<span>_LX</span></h1>
                            </div>
                            
                            <div class="content">
                                <div class="welcome-text">Hello {name},</div>
                                <p>Your account has been successfully verified and created! Welcome to BitLX—the official marketplace community for BIT Mesra. You can now log in, list items for sale, and browse active campus listings.</p>
                                
                                <p>Here are the account profile details currently registered in our database:</p>
                                
                                <div class="credential-box">
                                    <div class="credential-row">
                                        <span class="label">Full Name:</span>
                                        <span class="value">{name}</span>
                                    </div>
                                    <div class="credential-row">
                                        <span class="label">Email Address:</span>
                                        <span class="value">{email}</span>
                                    </div>
                                    <div class="credential-row">
                                        <span class="label">Hostel Number:</span>
                                        <span class="value">{h_number}</span>
                                    </div>
                                    <div class="credential-row">
                                        <span class="label">Room Number:</span>
                                        <span class="value">{r_number}</span>
                                    </div>
                                    <div class="credential-row">
                                        <span class="label">Phone Number:</span>
                                        <span class="value">{p_number}</span>
                                    </div>
                                    <div class="credential-row">
                                        <span class="label">Password:</span>
                                        <span class="value">{password}</span>
                                    </div>
                                </div>

                                <div class="caution-box">
                                    <div class="caution-title">⚠️ SECURITY WARNING & COMMUNITY GUIDELINES</div>
                                    <p style="margin: 0; color: #744210; font-size: 14px; line-height: 1.5;">
                                        BitLX is an exclusive network built for trusted peer-to-peer campus operations. If any provided profile credentials are found to be false, or if your account is associated with any form of marketplace misuse, scams, or fraudulent listings, <strong>your institutional email address will be permanently banned from this platform</strong>. 
                                    </p>
                                    <p style="margin: 10px 0 0 0; color: #744210; font-size: 14px; line-height: 1.5;">
                                        In the event of an account ban, you will be required to formally appeal by emailing <a href="mailto:bitlx4@gmail.com" style="color: #dd6b20; font-weight: bold; text-decoration: underline;">bitlx4@gmail.com</a> stating your valid justifications and reasons for an unban review.
                                    </p>
                                </div>
                            </div>
                            
                            <div class="footer">
                                &copy; 2026 BitLX Marketplace Network. All rights reserved.<br>
                                Automated system message. Please do not reply directly to this mail.
                            </div>
                        </div>
                    </body>
                    </html>
                    """

                welcome_email = sib_api_v3_sdk.SendSmtpEmail(
                    to=[{"email": email}],
                    sender={"email": "bitlx4@gmail.com", "name": "Bit-LX Support"},
                    subject="Account Successfully Registered - BitLX",
                    html_content=welcome_html_content 
                )
                
                api_instance.send_transac_email(welcome_email)
            except Exception as email_err:

                print(f"Welcome email failed to fire up: {str(email_err)}")

            return {"status": "success", "message": "otp verified and account registered"}
        else:
            return{"status":"error","message":"otp not verified"}
    except mysql.connector.Error as err:
        return {"message": "Database connection failed", "error": str(err)}
    finally:
        if cursor:
            cursor.close()
        if db and db.is_connected():
            db.close()


