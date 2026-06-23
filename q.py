BRIGHT=[]
stud_rec={100:(98,99,70,77,90),101:(100,100,80,85,90)}
def push_bright():
    for i in stud_rec:
        if sum(stud_rec[i])>=350:
            BRIGHT.append(i)
push_bright()