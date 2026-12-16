
on run
	set f to choose file with prompt "Vyber PDF:" of type {"com.adobe.pdf"}
	processFile(f)
end run

on open theFiles
	repeat with f in theFiles
		processFile(f)
	end repeat
end open

on processFile(f)
	set enginePath to (POSIX path of (path to me)) & "Contents/Resources/engine/engine"
	set src to POSIX path of f
	set oldText to text returned of (display dialog "Jaký pojem nahradit?" default answer "" with title "Nahradit v PDF" buttons {"Zrušit", "Další"} default button "Další" cancel button "Zrušit")
	if oldText is "" then return
	set newText to text returned of (display dialog "Nahradit „" & oldText & "“ za:" default answer "" with title "Nahradit v PDF" buttons {"Zrušit", "Další"} default button "Další" cancel button "Zrušit")
	set caseChoice to button returned of (display dialog "Rozlišovat velká a malá písmena?" with title "Nahradit v PDF" buttons {"Zrušit", "Ne", "Ano"} default button "Ano" cancel button "Zrušit")
	set flag to ""
	if caseChoice is "Ne" then set flag to " -i"
	
	set nm to do shell script "/usr/bin/basename " & quoted form of src
	set dirPath to do shell script "/usr/bin/dirname " & quoted form of src
	if nm ends with ".pdf" then set nm to text 1 thru -5 of nm
	set dst to POSIX path of (choose file name with prompt "Uložit upravené PDF jako:" default name (nm & "_upraveno.pdf") default location (POSIX file dirPath as alias))
	
	try
		set out to do shell script "LC_ALL=en_US.UTF-8 " & quoted form of enginePath & " -o " & quoted form of dst & flag & " -- " & quoted form of src & " " & quoted form of oldText & " " & quoted form of newText & " 2>&1"
	on error errMsg
		display dialog "Chyba:" & return & errMsg with title "Nahradit v PDF" buttons {"OK"} with icon stop
		return
	end try
	if out contains "nic nenalezeno" then
		display dialog "Pojem „" & oldText & "“ se v PDF nenašel." with title "Nahradit v PDF" buttons {"OK"}
	else
		set btn to button returned of (display dialog out with title "Hotovo" buttons {"OK", "Otevřít PDF"} default button "Otevřít PDF")
		if btn is "Otevřít PDF" then do shell script "open " & quoted form of dst
	end if
end processFile

