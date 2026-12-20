using terms from application "Notes"
on run argv
	set searchText to item 1 of argv
	set resultLimit to item 2 of argv as integer
	set resultRows to {}

	tell application "Notes"
		set allNotes to every note
		repeat with noteReference in allNotes
			if (count of resultRows) >= resultLimit then exit repeat
			try
				set noteTitle to my fieldText(name of noteReference)
				set noteBody to my fieldText(plaintext of noteReference)
				ignoring case
					set isMatch to (noteTitle contains searchText or noteBody contains searchText)
				end ignoring
				if isMatch then
					set noteModified to my fieldText(modification date of noteReference)
					if (length of noteBody) > 2400 then set noteBody to text 1 thru 2400 of noteBody
					set end of resultRows to noteTitle & (ASCII character 31) & noteModified & (ASCII character 31) & noteBody
				end if
			end try
		end repeat
	end tell

	set AppleScript's text item delimiters to (ASCII character 30)
	set resultText to resultRows as text
	set AppleScript's text item delimiters to ""
	return resultText
end run

on fieldText(rawValue)
	try
		set valueText to rawValue as text
	on error
		set valueText to ""
	end try
	set AppleScript's text item delimiters to {tab, return, linefeed, (ASCII character 30), (ASCII character 31)}
	set valueParts to text items of valueText
	set AppleScript's text item delimiters to " "
	set valueText to valueParts as text
	set AppleScript's text item delimiters to ""
	return valueText
end fieldText
end using terms from
