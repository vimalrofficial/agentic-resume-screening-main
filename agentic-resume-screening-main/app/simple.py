my_array = [7, 12, 9, 74, 11]
minVal = my_array[0]
minv1=[]
print("Array value is:", my_array)
for i in my_array:
    if i < minVal:
        minVal = i
    minv1.append(minVal)
m = min(my_array)
mx = max(my_array)
print('Lowest value:',minv1)
print("minimum value is:", m)
print("maximum value is:", mx)
my_array.pop()
print("popped value is:", my_array)
for i in range (2):
  a = int(input("Enter value for array :"))
  my_array.append(a)
print(my_array)
