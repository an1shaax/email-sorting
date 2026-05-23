import cv2
import mediapipe as mp
from gmail_loader import load_emails
from gmail_loader import delete_email


mp_draw=mp.solutions.drawing_utils
mp_hand=mp.solutions.hands

video=cv2.VideoCapture(0)

swipe_armed=False
pointer_hold_frames=0

gesture_history=[]
GESTURE_WINDOW=5

swipe_cooldown=0
drag_threshold=0.10
drag_start_x=None
drag_current_x=None
drag_distance=None

emails=[
                    {
                     "id":1,
                     "subject":"WQelcome",
                     "body":"thanks for signing up",
                     },
                    {
                      "id":2,
                     "subject":"Exam Schedule",
                     "body":"Exams start from 15th",
                     },
                     {
                        "id":3,
                        "subject": "Sale ends today",
                        "body": "Hurry! Flat 50% off on electronics. Offer valid till midnight."

                     }
                  ] 
                 
emails,gmail_service=load_emails(10)          
curr_email=0
email_open=False

def finger_is_up(tip,pip):
            return tip.y<pip.y


with mp_hand.Hands(min_detection_confidence=0.5,
                   min_tracking_confidence=0.5)as hands:
    
    while True:
        ret,image=video.read()
        image=cv2.flip(image,1)
        image=cv2.cvtColor(image,cv2.COLOR_BGR2RGB)
        image.flags.writeable=False
        results=hands.process(image)
        image.flags.writeable=True
        image=cv2.cvtColor(image,cv2.COLOR_RGB2BGR)

        display_text="SHOW_HAND"
        states=[]
        gesture="NO_HAND"
        swipe=None
  

        if swipe_cooldown>0:
           swipe_cooldown-=1
        
        if results.multi_hand_landmarks:
            for hand_index,hand_landmark in enumerate(results.multi_hand_landmarks):
                 mp_draw.draw_landmarks(image,hand_landmark,mp_hand.HAND_CONNECTIONS)


                 wrist=hand_landmark.landmark[0]
                 index_tip_landmark=hand_landmark.landmark[8]
                 index_pip_landmark=hand_landmark.landmark[6]
                 middle_tip_landmark=hand_landmark.landmark[12]
                 middle_pip_landmark=hand_landmark.landmark[10]
                 ring_tip_landmark=hand_landmark.landmark[16]
                 ring_pip_landmark=hand_landmark.landmark[14]
                 pinky_tip_landmark=hand_landmark.landmark[20]
                 pinky_pip_landmark=hand_landmark.landmark[18]
 


                 thumb_tip=hand_landmark.landmark[4]
                 thumb_ip=hand_landmark.landmark[3]


                 hand_label = results.multi_handedness[hand_index].classification[0].label



                 if hand_label=="Right":
     
                   thumb_state=1 if thumb_tip.x>thumb_ip.x else 0
                 else:
                   thumb_state=1 if thumb_tip.x<thumb_ip.x else 0
                 
                 
                 states=[thumb_state]
                 finger_pairs=[(index_tip_landmark,index_pip_landmark),(middle_tip_landmark,middle_pip_landmark),(ring_tip_landmark,ring_pip_landmark),(pinky_tip_landmark,pinky_pip_landmark)]
                 for tip,pip in finger_pairs:
       
                  if finger_is_up(tip,pip):
                   states.append(1)
                  else:
                   states.append(0)

                

                 if states[1]==1 and states[2]==0 and states[3]==0:
                  gesture="POINTER_FINGER"
                  

                 elif sum(states[1:])>=4:
                  gesture="OPEN_PALM"

                 elif sum(states[1:])==0:
                  gesture="FIST"

               

                 else:
                   gesture="UNKNOWN"

                 gesture_history.append(gesture)
                 if len(gesture_history)>GESTURE_WINDOW:
                      gesture_history.pop(0)

                 gesture=max(set(gesture_history),key=gesture_history.count)



                 if gesture=="OPEN_PALM" :
                   email_open=True

                 if gesture=="FIST":
                   email_open=False

                  
                


                 
                 


                 if curr_email<len(emails):
                   email=emails[curr_email]
                   if not email_open:
                     display_text="Subject:\n" + email["subject"]
                   else:
                     display_text="Email:\n"+email["body"]
                 else:
                  display_text="INBOX EMPTY"
                 
   
                    
                 if gesture=="POINTER_FINGER"and email_open:
                    pointer_hold_frames+=1
                 else:
                    pointer_hold_frames=0
                    swipe_armed=False
                    drag_start_x=None

                 if pointer_hold_frames>=5:
                    swipe_armed=True
                    

                 if swipe_armed:
                  curr_x=index_tip_landmark.x

                  if drag_start_x is None:
                      drag_start_x=curr_x
                      

                  else:
                      drag_current_x=curr_x
                      drag_distance=drag_current_x-drag_start_x

                      if drag_distance > drag_threshold:
                        swipe="RIGHT"
                        curr_email = min(curr_email + 1, len(emails) - 1)
                        drag_start_x=None
                        drag_distance=0
                        pointer_hold_frames=0
                        swipe_cooldown=7
                        swipe_armed=False

                      elif drag_distance < -drag_threshold:
                        swipe="LEFT"
                        delete_email(gmail_service,emails[curr_email]["id"])
                        curr_email=max(curr_email-1,0)
                        drag_start_x=None 
                        drag_distance=0
                        pointer_hold_frames=0
                        swipe_cooldown=7
                        swipe_armed=False

                      
                 if swipe_cooldown>0:
                         drag_distance=0

                      
                 

                 

                 if swipe=="RIGHT":
                      image[:]=(0,50,0)
                 elif swipe=="LEFT":
                      image[:]=(50,0,0)
    

    # DISPLAY

        
        cv2.putText(image,f"{gesture}",(30,40),cv2.FONT_HERSHEY_SIMPLEX,0.9,(255,255,255),2)
        cv2.putText(
    image,
    f"DIST: {round(drag_distance or 0,3)}",
    (30, 170),
    cv2.FONT_HERSHEY_SIMPLEX,
    0.6,
    (0,0,255),
    2
)

        cv2.putText(image,f"EMAIL:{curr_email+1}/{len(emails)}",(30,70),
        cv2.FONT_HERSHEY_COMPLEX,0.7,(0,200,255),2)
        if swipe:
         cv2.putText(image, f"SWIPED{swipe}",
                    (300, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0,0,255), 3)

        offset_x = 30
        if drag_start_x and drag_current_x:
            offset_x = int(30 + (drag_current_x - drag_start_x) * 600)

        y = 100
        for line in display_text.split("\n"):
            cv2.putText(image, line, (offset_x, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            y += 30

        cv2.imshow("Webcam", image)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

video.release()
cv2.destroyAllWindows()



  



   
                   


