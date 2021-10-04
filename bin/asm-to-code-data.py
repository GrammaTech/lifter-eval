import argparse
import json
import os
#Given a string extract address and instructions
#If instruction is .byte put address into data 
#Else put address into code 

Data = []
Code = []

DATA_INSTRUCTIONS = {".byte", ".string", "BYTE"}

# Parsing functions per tool used 
def ddisasm(file_name):
    with open(file_name,"r") as file:
        for line in file:
            tmp = line.strip().split(":")
            if(len(tmp) == 2):
                if(tmp[1] != ""):
                    line2parse(tmp[0],tmp[1].strip().split(" ")[0])
                
def retroWrite(file_name):
    with open(file_name,"r") as file:          
        for line in file:
            if( ":" in line):
                line2 = file.readline()
                line2 =  line2.strip().split(" ")[0]
                tmp = (line.strip()+line2).split(":")
                if(len(tmp) == 2):
                    line2parse(tmp[0].lstrip(".LC"),tmp[1])


# General Functions 
def line2parse(address, instr):
    try:
        address = int(address,16)
    except:
        return
    instr1 = instr.strip().split(" ")[0]
    if instr in DATA_INSTRUCTIONS:
        Data.append(address);
        if(instr1 == ".string"):
            instr.replace(".string","")
            for i in range(1,len(instr)):
                Data.append(address+i)    
    else:
        Code.append(address);


def truncate(og_data):
    if(len(og_data) <= 1):
        return og_data
    data = sorted(og_data)
    start = data[0]
    next_address = start+1
    tmp = []
    for i in range(1,len(data)):
        if(data[i] != next_address):
            if(start != data[i-1]):
                tmp.append(hex(start) + "-" + hex(data[i-1]))
            else:
                tmp.append(hex(data[i-1]))
            start = data[i]
        next_address = data[i]+1
    if(start != data[-1]):
        tmp.append(hex(start) + "-" + hex(data[-1]))
    else:
        tmp.append(hex(data[-1]))
    return tmp


#Test of the General Functions

def truncateTest():
    tmp = [1,2,3,4,5,6,7,8,9,10]
    print(truncate(tmp)) #[0x1-0xa]
    tmp = [1,2,3,4,5,6,7,8,9,10,12,13,14]
    print(truncate(tmp)) #[0x1-0xa, 0xc-0xe]
    tmp = [1,2,3,4,5,6,7,8,9,10,12,29]
    print(truncate(tmp)) #[0x1-0xa, 0xc, 0x1d]
    tmp = [1,10,2,11,3,12,4,56,13,5,14]
    print(truncate(tmp)) #[0x1-0x5, 0xa-0xe, 0x38]

    
        
def main():
    #truncateTest()
    parser = argparse.ArgumentParser(description='Given the dissambeler and assembly file get a file with addresses.')
                    
    parser.add_argument('dissasembler', type=str, nargs=1,
                    help='Name of Dissasembler Used ')
                    
    parser.add_argument('assembly_file_name', type=str, nargs=1,
                    help='Assembly File Path')
                    
    parser.add_argument('txt_file_name', type=str, nargs='?',
                    help='Text File to store information',
                    default = None)
                    
    args = parser.parse_args()
    if(not os.path.exists(args.assembly_file_name[0])):
        print("Assembly file not found")
        return 
           
    if(args.dissasembler[0] == "retro"):
        retroWrite(args.assembly_file_name[0]);
    elif(args.dissasembler[0] == "ddisasm"):
        ddisasm(args.assembly_file_name[0]);
    else:
        print("Dissasembler not handled")
        return
        
    storage = {
               "Data_Addresses" : truncate(Data),
               "Code_Addresses": truncate(Code)
              }
        
    if(args.txt_file_name):
        with open(args.txt_file_name[0], "w") as file:
            file.write(json.dumps(storage))
    else:
        print(storage);
        
           
if __name__ == '__main__':
    main()
