-- Sets, for every field of one table, in Manage Database > Advanced:
--   1) the DDL annotation (TSV column 3), and
--   2) the fm_common key of the display-name calculation (TSV column 4),
--      via Customize field display names > Specify.
-- TSV columns: table <tab> field <tab> annotation <tab> display name.
-- Usage: osascript annotate_fast.applescript <dry|write> <tsv path> <table name> <file name>
-- Needs Accessibility permission and FM Loupe cancelUnknownDialogs OFF (it cancels Manage Database).
-- Leaves Manage Database open: the caller clicks OK on it to commit (or Cancel to discard).
-- Uses direct element paths and polling, not "entire contents" and fixed waits, so it is fast.

on waitFor(procName, nameStart, wantPresent)
  tell application "System Events" to tell process procName
    repeat 100 times
      set here to exists (first window whose name starts with nameStart)
      if here is wantPresent then return true
      delay 0.05
    end repeat
  end tell
  return false
end waitFor

on lookupText(tsv, tname, fname, col)
  set cmd to "awk -F'\\t' -v t=" & quoted form of tname & " -v f=" & quoted form of fname & " '$1==t && $2==f {print $" & col & "; exit}' " & quoted form of tsv
  try
    return do shell script cmd
  on error
    return ""
  end try
end lookupText

on setCommon(calcText, nm)
  -- replaces the value of the "fm_common" key; empty result if the key is absent
  set tmp to do shell script "mktemp -t calc_in"
  do shell script "printf %s " & quoted form of calcText & " > " & quoted form of tmp
  try
    set res to do shell script "NM=" & quoted form of nm & " perl -0pe 'BEGIN{$n=$ENV{NM};$n=~s/\\\\/\\\\\\\\/g;$n=~s/\"/\\\\\"/g} $c=s/(\"fm_common\"\\s*;\\s*)\"(?:[^\"\\\\]|\\\\.)*\"/$1\"$n\"/; END{exit($c?0:1)}' " & quoted form of tmp
    do shell script "rm -f " & quoted form of tmp
    return res
  on error
    do shell script "rm -f " & quoted form of tmp
    return ""
  end try
end setCommon

on run argv
  set mode to item 1 of argv
  set tsv to item 2 of argv
  set tname to item 3 of argv
  set wname to item 4 of argv
  set dname to "Manage Database for “" & wname & "”"
  set out to ""
  tell application "System Events"
    tell process "FileMaker Pro"
      set frontmost to true
      if not (exists window dname) then
        keystroke "d" using {command down, shift down}
        if not (my waitFor("FileMaker Pro", dname, true)) then return "ERROR: Manage Database did not open"
        delay 0.5
      end if
      set tg to tab group 1 of window dname
      set pb to pop up button "Table:" of tg
      if ((value of pb) as text) is not tname then
        click pb
        delay 0.3
        click menu item tname of menu 1 of pb
        delay 0.5
      end if
      if ((value of pb) as text) is not tname then return "ERROR: table is " & ((value of pb) as text) & ", wanted " & tname
      set tb to table 1 of scroll area 1 of tg
      set n to count of rows of tb
      set out to out & tname & ": " & n & " fields" & linefeed
      repeat with r from 1 to n
        if not (exists window dname) then return out & "ERROR: Manage Database closed (is FM Loupe cancelUnknownDialogs off?)" & linefeed
        set selected of row r of tb to true
        set fname to (value of text field "Field Name:" of tg) as text
        set newText to my lookupText(tsv, tname, fname, 3)
        set dispName to my lookupText(tsv, tname, fname, 4)
        if newText is "" then
          set out to out & "  SKIP [" & fname & "]: no row in file" & linefeed
        else if mode is "dry" then
          set out to out & "  would set [" & fname & "] display: " & dispName & linefeed
        else
          click button "Advanced..." of tg
          if not (my waitFor("FileMaker Pro", "Advanced Options", true)) then return out & "ERROR: no Advanced window for " & fname & linefeed
          set aw to first window whose name starts with "Advanced Options"
          set value of text area 1 of scroll area 1 of aw to newText
          if dispName is not "" then
            set cb to checkbox "Customize field display names" of aw
            if (value of cb) is 0 then click cb
            repeat 3 times
              click button "Specify..." of aw
              if my waitFor("FileMaker Pro", "Specify Calculation", true) then exit repeat
            end repeat
            if not (exists (first window whose name starts with "Specify Calculation")) then
              click button "Cancel" of aw
              return out & "ERROR: no Specify window for " & fname & linefeed
            end if
            set sw to first window whose name starts with "Specify Calculation"
            repeat 60 times
              try
                set ed to text area 1 of scroll area 1 of splitter group 1 of sw
                if ((value of ed) as text) is not "" then exit repeat
              end try
              delay 0.1
            end repeat
            set newCalc to my setCommon((value of ed) as text, dispName)
            if newCalc is "" then
              click button "Cancel" of sw
              click button "Cancel" of aw
              return out & "ERROR: no fm_common key for " & fname & linefeed
            end if
            set value of ed to newCalc
            click button "OK" of sw
            my waitFor("FileMaker Pro", "Specify Calculation", false)
          end if
          click button "OK" of aw
          my waitFor("FileMaker Pro", "Advanced Options", false)
          set out to out & "  set [" & fname & "] display: " & dispName & linefeed
        end if
      end repeat
    end tell
  end tell
  return out
end run
