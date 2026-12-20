using terms from application "Mail"
on run argv
	set searchText to item 1 of argv
	set resultLimit to item 2 of argv as integer
	set resultRows to {}

	tell application "Mail"
		set matchingMessages to (every message of inbox whose (subject contains searchText or sender contains searchText or content contains searchText))
		repeat with messageReference in matchingMessages
			if (count of resultRows) >= resultLimit then exit repeat
			try
				set messageSubject to my fieldText(subject of messageReference)
				set messageSender to my fieldText(sender of messageReference)
				set messageDate to my fieldText(date received of messageReference)
				set messageBody to my fieldText(content of messageReference)
				if (length of messageBody) > 2400 then set messageBody to text 1 thru 2400 of messageBody
				set end of resultRows to messageSubject & (ASCII character 31) & messageSender & (ASCII character 31) & messageDate & (ASCII character 31) & messageBody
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
