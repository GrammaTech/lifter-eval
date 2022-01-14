binaries_path = "/lifter-eval/binaries/"

result_dir = "/lifter-eval/results"
storage_dir = "/lifter-eval/storage"

angr_script="/lifter-eval/bin/angrExtraction.py"

ghidra_script_dir="/lifter-eval/bin/Ghidra"
analyzeHeadlessDir = "/ghidra_10.1.1_PUBLIC/support/analyzeHeadless"

retroCommand = "/retrowrite/retrowrite"
retro_code_data_script="/lifter-eval/bin/asm/asmToCodeData.py"
retro_symbol_script="/lifter-eval/bin/asm/asmToSymbol.py"
retro_function_script="/lifter-eval/bin/asm/asmToFunctionData.py"

ddisasm_code_data_script="/lifter-eval/bin/asm/asmToCodeData.py"
ddisasm_symbol_script="/lifter-eval/bin/asm/asmToSymbol.py"
gtirb_script="/lifter-eval/bin/gtirbExtraction.py"

import os

def runAngrCommand(bin_location, mode, output_file_name):    
    os.system("python3 " + angr_script + " " + bin_location + " " + mode + " " + output_file_name)
    
def angrInformation(_file):
    #Get Symbol Information
    runAngrCommand( _file, "symbols", result_dir +"/"+os.path.basename(_file)+".angr.symbol.json")  
    #Get Code Data Information
    runAngrCommand( _file, "code", result_dir +"/"+os.path.basename(_file)+".angr.code_data.json")
    #Get Function Bound Information
    runAngrCommand( _file, "function", result_dir +"/"+os.path.basename(_file)+".angr.function.json")

def runGhidraCommand(script_dir, bin_location, mode, file_name):    
    os.system(analyzeHeadlessDir+" /ghidra_project ghidra_project_name -scriptPath "+ghidra_script_dir+" -import "+bin_location+" -overwrite -postScript ghidraExtraction.py "+mode+" "+file_name)
    
def ghidraInformation(_file):
    #Get Symbol Information
    runGhidraCommand("/lifter-eval/bin/Ghidra", _file, "symbols", result_dir +"/" +os.path.basename(_file)+".ghidra.symbols.json")  
    #Get Code Data Information
    runGhidraCommand("/lifter-eval/bin/Ghidra", _file, "code", result_dir +"/"+os.path.basename(_file)+".ghidra.code_data.json")
    #Get Function Bound Information
    runGhidraCommand("/lifter-eval/bin/Ghidra", _file, "function", result_dir +"/"+os.path.basename(_file)+".ghidra.function.json")
    
def getRetroAsm(_file):
    #Get the asm via retrowrite
    asm_file = storage_dir+"/"+os.path.basename(_file)+".retro.s"
    os.system(retroCommand + " --ignore-no-pie -s " + _file + " " + asm_file)
    return asm_file
  
def retroInformation(_file):
    asm_file = getRetroAsm(_file)
    #Get Code Data Information
    os.system("python " + retro_code_data_script + " retro " + asm_file  + " " + result_dir +"/"+os.path.basename(_file)+".retro.code_data.json")
    #Get Symbol Data
    os.system("python " + retro_symbol_script + " retro " + asm_file  + " " + result_dir +"/"+os.path.basename(_file)+".retro.symbol.json")
    #Get Function Data
    os.system("python " + retro_function_script + " retro " + asm_file  + " " + result_dir +"/"+os.path.basename(_file)+".retro.symbol.json")

def getDdisasmAsm(_file):
    #Get the ddisasm and gtirb files via ddisasm
    gtirb_file = storage_dir+"/"+os.path.basename(_file)+".gtirb"
    asm_file = storage_dir+"/"+os.path.basename(_file)+".ddisasm.s"
    os.system("ddisasm " + _file + " --ir " + gtirb_file + " --asm " + asm_file +" --debug")
    return (gtirb_file, asm_file)
    
def ddisasmInformation(_file):
    (gtirb_file, asm_file) = getDdisasmAsm(_file)
    #Get Code Data Information
    os.system("python " + ddisasm_code_data_script + " ddisasm " + asm_file  + " " + result_dir +"/"+os.path.basename(_file)+".ddisasm.code_data.json")
    #Get Symbol Data
    os.system("python " + ddisasm_symbol_script + " ddisasm " + asm_file  + " " + result_dir +"/"+os.path.basename(_file)+".ddisasm.symbol.json")
    #Use Gtirb to find function bound information
    gtirbInformation(gtirb_file, _file)

def runGtirbCommand(bin_location, mode, output_file_name):    
    os.system("python " + gtirb_script + " " + bin_location + " " + mode + " " + output_file_name) 
    
def gtirbInformation(gtirb_file, _file):
    #Get Function Data
    runGtirbCommand(gtirb_file, "function", result_dir +"/"+os.path.basename(_file)+".gtirb.function.json")
    #Get Symbol Data
    runGtirbCommand(gtirb_file, "symbol", result_dir +"/"+os.path.basename(_file)+".gtirb.symbol.json")
    
def runner(_file):
    angrInformation(_file)
    ghidraInformation(_file)
    retroInformation(_file)
    ddisasmInformation(_file)


def mk_dir(_file):
    if(not os.path.exists(_file)):
        os.makedirs(_file)

def setup():
    mk_dir(result_dir)
    mk_dir("/ghidra_project")
    mk_dir(storage_dir)
    
def main():    
    setup()
    files = []
    for (dirpath, dirnames, filenames) in os.walk(binaries_path):
        for f in filenames:
            files.append(dirpath + "/" + f)
    
    for _file in files:
        runner(_file)
    return 0
    
if __name__ == '__main__':
    main()
