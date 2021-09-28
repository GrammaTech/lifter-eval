import argparse
import json
import os
#Given a string extract address and instructions
#If instruction is .byte put address into data 
#Else put address into code 

Data = []
Code = []

DATA_INSTRUCTIONS = {".byte", ".string", "BYTE"}

def line2parse(address, instr):
    try:
        hex(int(address,16))
    except:
        return
    instr1 = instr.strip().split(" ")[0]
    if instr in DATA_INSTRUCTIONS:
        Data.append(address);
        if(instr1 == ".string"):
            instr.replace(".string","")
            for i in range(1,len(instr)):
                Data.append(hex(int(address,16)+i).lstrip("0x"))
            Data.append(address);        
    else:
        Code.append(address);


def truncate(data):
    if(len(data) <= 1):
        return data
    start = data[0]
    next_address = hex(int(start,16)+1).lstrip("0x")
    tmp = []
    for i in range(1,len(data)):
        if(data[i] != next_address):
            if(start != data[i-1]):
                tmp.append(start + "-" + data[i-1])
            else:
                tmp.append(data[i-1])
            start = data[i]
        next_address = hex(int(data[i],16)+1).lstrip("0x")
    if(start != data[-1]):
        tmp.append(start + "-" + data[-1])
    else:
        tmp.append(data[-1])
    return tmp


class Ddisasm:
    def __init__(self, file_name):
        with open(file_name,"r") as file:
            for line in file:
                tmp = line.strip().split(":")
                if(len(tmp) == 2):
                    if(tmp[1] != ""):
                        line2parse(tmp[0],tmp[1].strip().split(" ")[0])
                
class RetroWrite:
    def __init__(self, file_name):
        with open(file_name,"r") as file:          
            for line in file:
                if( ":" in line):
                    line2 = file.readline()
                    line2 =  line2.strip().split(" ")[0]
                    tmp = (line.strip()+line2).split(":")
                    if(len(tmp) == 2):
                        line2parse(tmp[0].lstrip(".LC"),tmp[1])
        
def main():
    parser = argparse.ArgumentParser(description='Given the dissambeler and assembly file get a file with addresses.')
                    
    parser.add_argument('dissasembler', type=str, nargs=1,
                    help='Name of Dissasembler Used ')
                    
    parser.add_argument('assembly_file_name', type=str, nargs=1,
                    help='Assembly File Path')
                    
    parser.add_argument('txt_file_name', type=str, nargs=1,
                    help='Text File to store information')
                    
    args = parser.parse_args()
    if(not os.path.exists(args.assembly_file_name[0])):
        print("Assembly file not found")
        return 
           
    if(args.dissasembler[0] == "retro"):
        tmp = RetroWrite(args.assembly_file_name[0]);
    elif(args.dissasembler[0] == "ddisasm"):
        tmp = Ddisasm(args.assembly_file_name[0]);
    else:
        print("Dissasembler not handled")
        return
        
    with open(args.txt_file_name[0], "w") as file:
        file.write(json.dumps({"Data_Addresses" : truncate(Data),
        "Code_Addresses": truncate(Code)}))
           
if __name__ == '__main__':
    main()